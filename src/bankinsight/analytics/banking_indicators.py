"""Headline indicators (KPIs) with comparison periods and data dates.

Each KPI reports its own latest period: indicators are published at different frequencies and lags, so
the dashboard never implies that all figures refer to the same date.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from bankinsight.processing.transformations import change, growth, series
from bankinsight.utils.configuration import all_indicators

# (indicator, comparison) - "growth" for amounts (percent change), "change" for rates (percentage points)
EXECUTIVE_KPIS: list[tuple[str, str]] = [
    ("fsi_total_assets", "growth"),
    ("odc_private_credit", "growth"),
    ("odc_deposits", "growth"),
    ("npl_ratio", "change"),
    ("capital_adequacy_ratio", "change"),
    ("return_on_assets", "change"),
    ("liquid_assets_to_total_assets", "change"),
    ("boz_policy_rate", "change"),
    ("cpi_inflation_yoy", "change"),
    ("xr_zmw_usd_avg", "growth"),
    ("wb_account_ownership", "change"),
    ("fas_mm_accounts_active_per_1000", "growth"),
]


@dataclass
class Kpi:
    indicator_id: str
    name: str
    unit: str
    period: str
    value: float
    comparison_period: str | None
    delta: float | None
    delta_kind: str  # "% yoy" or "pp yoy" or "pp since previous decision"
    source_id: str
    status: str


def _label(d: pd.Timestamp, freq: str) -> str:
    return {"Q": str(pd.Period(d, "Q")), "M": d.strftime("%Y-%m"), "A": str(d.year)}.get(freq, d.strftime("%Y-%m-%d"))


def kpi(obs: pd.DataFrame, indicator_id: str, how: str = "growth") -> Kpi | None:
    cat = all_indicators().get(indicator_id)
    s = series(obs, indicator_id)
    if cat is None or s.empty:
        return None
    freq = cat["frequency"]
    last = s.index[-1]
    rows = obs[(obs["indicator_id"] == indicator_id) & (obs["period_end"] == last)]
    src = rows["source_id"].iloc[0] if len(rows) else cat["source"]
    delta = comp = None
    kind = ""
    if freq in ("M", "Q", "A"):
        d = (growth(s, freq, "yoy") if how == "growth" else change(s, freq, "yoy")).iloc[-1]
        if pd.notna(d):
            delta, comp = float(d), _label(last - pd.DateOffset(years=1), freq)
            kind = "% yoy" if how == "growth" else "pp yoy"
    elif len(s) > 1:
        delta, comp, kind = float(s.iloc[-1] - s.iloc[-2]), _label(s.index[-2], freq), "pp vs previous decision"
    return Kpi(indicator_id, cat["name"], cat["unit"], _label(last, freq), float(s.iloc[-1]), comp, delta, kind,
               src, cat.get("status", "verified"))


def executive_kpis(obs: pd.DataFrame) -> list[Kpi]:
    return [k for k in (kpi(obs, i, h) for i, h in EXECUTIVE_KPIS) if k is not None]


def coverage(obs: pd.DataFrame) -> pd.DataFrame:
    """Per indicator: number of usable observations, first/last period, excluded rows."""
    g = obs.groupby("indicator_id")
    out = pd.DataFrame({
        "observations": g.apply(lambda d: int((d["quality_flag"] == "ok").sum())),
        "excluded": g.apply(lambda d: int((d["quality_flag"] != "ok").sum())),
        "first_period": g.apply(lambda d: d.loc[d["period_end"].idxmin(), "period"]),
        "last_period": g.apply(lambda d: d.loc[d["period_end"].idxmax(), "period"]),
        "last_period_end": g["period_end"].max(),
    })
    cat = all_indicators()
    out["name"] = [cat.get(i, {}).get("name", i) for i in out.index]
    out["frequency"] = [cat.get(i, {}).get("frequency") for i in out.index]
    out["status"] = [cat.get(i, {}).get("status", "verified") for i in out.index]
    return out.reset_index()
