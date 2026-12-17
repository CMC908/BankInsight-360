"""Validation of observations.

Every check produces issue records (check, severity, indicator, period, detail). Errors exclude the
affected rows from analysis via ``quality_flag`` (the rows are kept and visible in the Data Explorer);
warnings are reported. Nothing is corrected or filled silently.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from bankinsight.processing.standardization import check_catalogue_units
from bankinsight.processing.transformations import missing_periods, series, to_annual
from bankinsight.utils.configuration import all_indicators, settings

ISSUE_COLUMNS = ["check", "severity", "indicator_id", "period", "detail"]


def _issue(check: str, severity: str, ind: str | None, period: str | None, detail: str) -> dict[str, Any]:
    return {"check": check, "severity": severity, "indicator_id": ind, "period": period, "detail": detail}


def validate(obs: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (observations with quality_flag, issues)."""
    out = obs.copy()
    out["quality_flag"] = "ok"
    issues: list[dict[str, Any]] = []
    cat = all_indicators()

    unknown = sorted(set(out["indicator_id"]) - set(cat))
    for k in unknown:
        issues.append(_issue("catalogue", "error", k, None, "indicator not in config/indicators.yaml"))
    out.loc[out["indicator_id"].isin(unknown), "quality_flag"] = "excluded:unknown_indicator"

    bad_units = check_catalogue_units(out[~out["indicator_id"].isin(unknown)])
    for r in bad_units.itertuples():
        issues.append(_issue("unit", "error", r.indicator_id, r.period, f"unit {r.unit} != catalogue unit"))
    out.loc[bad_units.index, "quality_flag"] = "excluded:unit_mismatch"

    src_bad = out["note"].astype(str).str.startswith("source_inconsistent")
    for r in out[src_bad].itertuples():
        issues.append(_issue("source_consistency", "error", r.indicator_id, r.period, r.note))
    out.loc[src_bad, "quality_flag"] = "excluded:source_inconsistent"

    key = ["indicator_id", "period"]
    dup = out[out.duplicated(key, keep=False)]
    if not dup.empty:
        nvals = dup.groupby(key)["value"].nunique()
        for (ind, per), n in nvals.items():
            rows = out[(out["indicator_id"] == ind) & (out["period"] == per)]
            if n == 1:
                out.loc[rows.index[1:], "quality_flag"] = "excluded:duplicate"
                issues.append(_issue("duplicate", "info", ind, per, f"{len(rows)} identical rows; one kept"))
            else:
                out.loc[rows.index, "quality_flag"] = "excluded:conflicting_duplicate"
                issues.append(_issue("duplicate", "error", ind, per, f"conflicting values {sorted(rows['value'])}"))

    ranges = settings()["validation"]["ranges"]
    for unit, (lo, hi) in ranges.items():
        sel = (out["unit"] == unit) & ((out["value"] < lo) | (out["value"] > hi))
        for r in out[sel].itertuples():
            issues.append(_issue("range", "error", r.indicator_id, r.period, f"{r.value} outside [{lo}, {hi}] {unit}"))
        out.loc[sel, "quality_flag"] = "excluded:out_of_range"
    neg = out["unit"].isin(["COUNT", "PER_1000_ADULTS", "PER_100K_ADULTS", "INDEX"]) & (out["value"] < 0)
    for r in out[neg].itertuples():
        issues.append(_issue("range", "error", r.indicator_id, r.period, f"negative value {r.value}"))
    out.loc[neg, "quality_flag"] = "excluded:negative"

    for ind, grp in out[out["quality_flag"] == "ok"].groupby("indicator_id"):
        freq = grp["frequency"].iloc[0]
        gaps = missing_periods(grp.set_index("period_end")["value"].sort_index(), freq)
        if gaps:
            shown = ", ".join(d.strftime("%Y-%m" if freq != "A" else "%Y") for d in gaps[:6])
            issues.append(_issue("gaps", "warning", ind, None,
                                 f"{len(gaps)} missing {freq} periods inside the range (not filled): {shown}"
                                 + (" ..." if len(gaps) > 6 else "")))
        status = cat.get(ind, {}).get("status")
        if status == "excluded":
            out.loc[grp.index, "quality_flag"] = "excluded:catalogue_status"
            issues.append(_issue("catalogue", "warning", ind, None, cat[ind].get("limitation", "excluded in catalogue")))
    return out, pd.DataFrame(issues, columns=ISSUE_COLUMNS)


def cross_checks(obs: pd.DataFrame) -> list[dict[str, Any]]:
    """Compare independent sources for the same quantity. Returns one record per check."""
    results = []
    cfg = {c["name"]: c for c in settings()["validation"]["cross_checks"]}

    def record(name: str, diffs: pd.Series, tol: float, unit: str, detail: str, fmt: str = "%Y") -> None:
        n = int(len(diffs))
        max_diff = float(diffs.max()) if n else np.nan
        outside = diffs[diffs > tol]
        results.append({"check": name, "compared": n, "within_tolerance": n - len(outside),
                        "max_abs_difference": None if np.isnan(max_diff) else round(max_diff, 4),
                        "tolerance": tol, "unit": unit, "passed": bool(n > 0 and outside.empty),
                        "outside_tolerance": {d.strftime(fmt): round(float(v), 4) for d, v in outside.items()},
                        "detail": detail})

    name = "Computed NPL ratio (Q4) vs World Bank NPL ratio"
    npl, wb = series(obs, "npl_ratio"), series(obs, "wb_npl_ratio")
    if not npl.empty and not wb.empty:
        q4 = to_annual(npl, "Q", "last")
        both = pd.concat([q4.rename("computed"), wb.rename("wb")], axis=1).dropna()
        d = (both["computed"] - both["wb"]).abs()
        record(name, d, cfg[name]["tolerance"], "percentage points",
               f"years {both.index.min().year}-{both.index.max().year}" if len(both) else "no overlap")

    name = "IMF CPI year-on-year vs ZamStats release"
    imf, zs = series(obs, "cpi_inflation_yoy"), series(obs, "zamstats_inflation")
    if not imf.empty and not zs.empty:
        both = pd.concat([imf.round(1).rename("imf"), zs.rename("zamstats")], axis=1).dropna()
        d = (both["imf"] - both["zamstats"]).abs()
        record(name, d, cfg[name]["tolerance"], "percentage points",
               "IMF value rounded to 1 decimal like the release", "%Y-%m")

    name = "FAS commercial-bank deposits vs FAS deposits % GDP x WB GDP"
    dep, gdp, sh = series(obs, "fas_bank_deposits"), series(obs, "wb_gdp_lcu"), series(obs, "fas_bank_deposits_gdp")
    if not dep.empty and not gdp.empty and not sh.empty:
        both = pd.concat([dep.rename("dep"), (sh * gdp / 100).rename("implied")], axis=1).dropna()
        d = 100 * (both["dep"] / both["implied"] - 1).abs()
        record(name, d, cfg[name]["tolerance_pct"], "percent",
               "Confirms IMF XDC values are in kwacha units (not millions). A year outside tolerance usually means "
               "FAS used a different GDP estimate (vintage) than the current World Bank figure, typically for the "
               "latest year.")
    return results
