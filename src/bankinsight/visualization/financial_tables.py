"""Display formatting. Stored values are never changed; these functions only produce labels."""

from __future__ import annotations

import math

import pandas as pd

from bankinsight.utils.configuration import units

_SCALES = [(1e12, "tn"), (1e9, "bn"), (1e6, "mn"), (1e3, "k")]


def format_zmw(value_in_kwacha: float, decimals: int = 2) -> str:
    """K 12.35 bn style label from a value in kwacha (convert ZMW_TH/ZMW_MN first)."""
    if value_in_kwacha is None or (isinstance(value_in_kwacha, float) and math.isnan(value_in_kwacha)):
        return "n/a"
    v = float(value_in_kwacha)
    sign = "-" if v < 0 else ""
    v = abs(v)
    for scale, suffix in _SCALES:
        if v >= scale:
            return f"{sign}K {v / scale:,.{decimals}f} {suffix}"
    return f"{sign}K {v:,.{decimals}f}"


def format_value(value: float, unit: str, decimals: int | None = None) -> str:
    """Human label for a value in a catalogue unit."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "n/a"
    u = units().get(unit, {})
    kind = u.get("kind")
    if kind == "currency":
        return format_zmw(value * float(u.get("scale", 1)), 2 if decimals is None else decimals)
    d = 2 if decimals is None else decimals
    if unit in ("PCT",):
        return f"{value:,.{d}f}%"
    if unit == "PCT_GDP":
        return f"{value:,.{d}f}% of GDP"
    if unit == "PCT_POINTS":
        return f"{value:+,.{d}f} pp"
    if unit in ("ZMW_PER_USD", "ZMW_PER_EUR"):
        return f"K {value:,.{max(d, 2)}f} per {'USD' if unit.endswith('USD') else 'EUR'}"
    if unit == "COUNT":
        return f"{value:,.0f}"
    if unit in ("PER_1000_ADULTS", "PER_100K_ADULTS"):
        return f"{value:,.1f} {u.get('label', '')}".strip()
    return f"{value:,.{d}f}"


def format_delta(delta: float | None, kind: str) -> str | None:
    if delta is None or (isinstance(delta, float) and math.isnan(delta)):
        return None
    if kind.startswith("%"):
        return f"{delta:+.1f}% {kind[2:]}".strip()
    return f"{delta:+.2f} {kind}"


def display_table(df: pd.DataFrame, money_cols_th: list[str] | None = None, pct_cols: list[str] | None = None) -> pd.DataFrame:
    """Copy with ZMW-thousand columns shown in K mn and percent columns rounded."""
    out = df.copy()
    for c in money_cols_th or []:
        if c in out:
            out[c] = out[c].map(lambda v: format_zmw(v * 1000) if pd.notna(v) else "n/a")
    for c in pct_cols or []:
        if c in out:
            out[c] = out[c].map(lambda v: f"{v:.1f}%" if pd.notna(v) else "n/a")
    return out
