"""Frequency-aware transformations.

Growth rates are computed by matching each period with the period exactly one year / quarter / month
earlier (by date), never by shifting rows. A missing comparison period gives NaN - incompatible
periods are never combined and gaps are never filled.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

OFFSETS = {"yoy": pd.DateOffset(years=1), "qoq": pd.DateOffset(months=3), "mom": pd.DateOffset(months=1)}
VALID = {"A": ("yoy",), "Q": ("yoy", "qoq"), "M": ("yoy", "mom", "qoq")}
PERIODS_PER_YEAR = {"A": 1, "Q": 4, "M": 12}


def series(obs: pd.DataFrame, indicator_id: str, use_flagged: bool = False) -> pd.Series:
    """One indicator as a Series indexed by period_end (sorted). Flagged rows are excluded by default."""
    f = obs[obs["indicator_id"] == indicator_id]
    if not use_flagged and "quality_flag" in f:
        f = f[f["quality_flag"] == "ok"]
    s = f.set_index("period_end")["value"].sort_index()
    s.name = indicator_id
    return s


def _period_end(d: pd.Timestamp, frequency: str) -> pd.Timestamp:
    if frequency in ("M", "Q"):
        return (d + pd.offsets.MonthEnd(0)).normalize()
    if frequency == "A":
        return pd.Timestamp(d.year, 12, 31)
    return d


def growth(s: pd.Series, frequency: str, kind: str = "yoy", log: bool = False) -> pd.Series:
    """Percentage change against the matching earlier period (yoy, qoq or mom)."""
    if kind not in VALID.get(frequency, ()):
        raise ValueError(f"{kind} growth is not defined for frequency {frequency}")
    prev_idx = [_period_end(d - OFFSETS[kind], frequency) for d in s.index]
    prev = s.reindex(prev_idx).to_numpy()
    cur = s.to_numpy()
    with np.errstate(divide="ignore", invalid="ignore"):
        g = 100 * (np.log(cur / prev)) if log else 100 * (cur / prev - 1)
    out = pd.Series(g, index=s.index, name=f"{s.name}_{kind}")
    out[(prev == 0) | np.isnan(prev)] = np.nan
    return out


def change(s: pd.Series, frequency: str, kind: str = "yoy") -> pd.Series:
    """Absolute change (e.g. percentage points for rates) against the matching earlier period."""
    prev_idx = [_period_end(d - OFFSETS[kind], frequency) for d in s.index]
    return pd.Series(s.to_numpy() - s.reindex(prev_idx).to_numpy(), index=s.index, name=f"{s.name}_{kind}_chg")


def full_index(s: pd.Series, frequency: str) -> pd.DatetimeIndex:
    rule = {"M": "ME", "Q": "QE-DEC", "A": "YE-DEC"}[frequency]
    return pd.date_range(s.index.min(), s.index.max(), freq=rule)


def missing_periods(s: pd.Series, frequency: str) -> list[pd.Timestamp]:
    if s.empty or frequency not in ("M", "Q", "A"):
        return []
    return [d for d in full_index(s, frequency) if d not in s.index]


def rolling_mean(s: pd.Series, frequency: str, window: int) -> pd.Series:
    """Rolling mean over ``window`` consecutive periods; a window that contains a gap gives NaN."""
    full = s.reindex(full_index(s, frequency))
    return full.rolling(window, min_periods=window).mean().reindex(s.index)


def step_to_month_end(events: pd.Series, start: pd.Timestamp, end: pd.Timestamp) -> pd.Series:
    """Value in force at each month end, from dated decisions (e.g. the policy rate).

    Months before the first decision are NaN (unknown), not back-filled.
    """
    months = pd.date_range(start, end, freq="ME")
    ev = events.sort_index()
    out = pd.Series(np.nan, index=months)
    for m in months:
        prior = ev[ev.index <= m]
        if not prior.empty:
            out[m] = prior.iloc[-1]
    return out


def to_annual(s: pd.Series, frequency: str, how: str = "last") -> pd.Series:
    """Annual values from monthly/quarterly data. Only complete years are returned.

    how = "last" (stock at year end; requires the December / Q4 observation) or "mean" (requires all periods).
    """
    if frequency == "A":
        return s
    per = PERIODS_PER_YEAR[frequency]
    g = s.groupby(s.index.year)
    if how == "last":
        ok = [y for y, grp in g if grp.index.max().month == 12]
        vals = g.last()
    elif how == "mean":
        ok = [y for y, grp in g if len(grp) == per]
        vals = g.mean()
    else:
        raise ValueError(how)
    out = vals.loc[ok]
    out.index = [pd.Timestamp(y, 12, 31) for y in out.index]
    return out


def cagr(s: pd.Series) -> float:
    """Compound annual growth rate (%) between the first and last observation."""
    s = s.dropna()
    if len(s) < 2 or s.iloc[0] <= 0 or s.iloc[-1] <= 0:
        return float("nan")
    years = (s.index[-1] - s.index[0]).days / 365.25
    return float(100 * ((s.iloc[-1] / s.iloc[0]) ** (1 / years) - 1)) if years > 0 else float("nan")
