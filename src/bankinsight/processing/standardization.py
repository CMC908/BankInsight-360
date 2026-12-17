"""Units and currency standardisation.

Rules:
- Each indicator has one unit (config/indicators.yaml). Observations keep that unit.
- Kwacha amounts can be converted between scales (ZMW, ZMW_TH, ZMW_MN, ZMW_BN) only through
  ``convert``; converting between different kinds (e.g. percent to kwacha) raises UnitMismatchError.
- Display formatting (K 1.23 bn) is separate from stored values (visualization.financial_tables).
- Kwacha rebasing: on 1 January 2013 the kwacha was rebased at 1,000 old = 1 new. Exchange-rate
  observations before 2013 that are clearly in old kwacha are converted by ``rebase_old_kwacha_fx``
  with an explicit note; no other series needed it (checked in validation).
"""

from __future__ import annotations

import pandas as pd

from bankinsight.utils.configuration import all_indicators, units


class UnitMismatchError(ValueError):
    """Attempt to combine or convert incompatible units."""


def unit_info(code: str) -> dict:
    u = units()
    if code not in u:
        raise UnitMismatchError(f"Unknown unit {code!r}")
    return u[code]


def convert(values: pd.Series | float, from_unit: str, to_unit: str) -> pd.Series | float:
    """Convert kwacha amounts between scales. Same-unit conversion is the identity."""
    if from_unit == to_unit:
        return values
    a, b = unit_info(from_unit), unit_info(to_unit)
    if a["kind"] != "currency" or b["kind"] != "currency" or a.get("currency") != b.get("currency"):
        raise UnitMismatchError(f"Cannot convert {from_unit} to {to_unit}")
    return values * (a["scale"] / b["scale"])


def require_same_unit(*unit_codes: str) -> str:
    """Return the common unit or raise (used before adding or comparing series)."""
    s = set(unit_codes)
    if len(s) != 1:
        raise UnitMismatchError(f"Series have different units: {sorted(s)}")
    return s.pop()


def check_catalogue_units(obs: pd.DataFrame) -> pd.DataFrame:
    """Rows whose unit differs from the catalogue unit of their indicator."""
    cat = all_indicators()
    expected = obs["indicator_id"].map(lambda k: cat.get(k, {}).get("unit"))
    return obs[expected != obs["unit"]]


REBASE_DATE = pd.Timestamp("2013-01-01")


def rebase_old_kwacha_fx(obs: pd.DataFrame, indicator_ids: tuple[str, ...] = ("xr_zmw_usd_avg", "xr_zmw_usd_eop",
                                                                              "xr_zmw_eur_avg")) -> tuple[pd.DataFrame, int]:
    """Divide pre-2013 exchange rates by 1,000 if (and only if) the series is in old kwacha.

    Detection: the last pre-2013 value is more than 100 times the first 2013 value. Returns the frame
    and the number of converted rows; converted rows get a note.
    """
    out = obs.copy()
    n = 0
    for ind in indicator_ids:
        sel = out["indicator_id"] == ind
        if not sel.any():
            continue
        s = out[sel].sort_values("period_end")
        before, after = s[s["period_end"] < REBASE_DATE], s[s["period_end"] >= REBASE_DATE]
        if before.empty or after.empty:
            continue
        if before["value"].iloc[-1] > 100 * after["value"].iloc[0]:
            idx = before.index
            out.loc[idx, "value"] = out.loc[idx, "value"] / 1000.0
            out.loc[idx, "note"] = (out.loc[idx, "note"] + " converted from old kwacha (/1000, 2013 rebasing)").str.strip()
            n += len(idx)
    return out, n
