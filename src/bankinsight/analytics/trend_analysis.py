"""Trend and relationship analysis.

Correlations describe co-movement only. They do not show causation, are sensitive to the period
chosen, and trending series are often correlated for no economic reason; the dashboard therefore also
shows correlations of year-on-year changes.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from bankinsight.processing.transformations import growth, rolling_mean, series, to_annual
from bankinsight.utils.configuration import all_indicators

CORRELATION_CAVEAT = ("Correlation is not causation. Values describe how the series moved together over the "
                      "selected period only; shared trends, inflation and exchange-rate effects can create "
                      "correlation without any direct relationship.")


def align_monthly(obs: pd.DataFrame, indicator_ids: list[str], transform: str = "level") -> pd.DataFrame:
    """Monthly panel. Quarterly series are placed on quarter-end months only (no interpolation);
    annual series are excluded (too few points)."""
    cat = all_indicators()
    cols = {}
    for ind in indicator_ids:
        s = series(obs, ind)
        freq = cat[ind]["frequency"]
        if s.empty or freq not in ("M", "Q"):
            continue
        if transform == "yoy":
            s = growth(s, freq, "yoy") if cat[ind]["unit"] not in ("PCT", "PCT_GDP") else s - s.reindex(
                [d - pd.DateOffset(years=1) + pd.offsets.MonthEnd(0) for d in s.index]).to_numpy()
        cols[ind] = s
    return pd.DataFrame(cols).sort_index()


def correlation(panel: pd.DataFrame, min_pairs: int = 12) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Pearson correlation using pairwise complete observations; pairs with fewer than ``min_pairs``
    overlapping periods are blanked. Returns (correlations, number of pairs)."""
    corr = panel.corr(min_periods=min_pairs)
    mask = panel.notna().astype(int)
    pairs = mask.T @ mask
    return corr, pairs


def rolling(obs: pd.DataFrame, indicator_id: str, window: int) -> pd.DataFrame:
    freq = all_indicators()[indicator_id]["frequency"]
    s = series(obs, indicator_id)
    return pd.DataFrame({"value": s, f"rolling_{window}": rolling_mean(s, freq, window)})


def yoy_table(obs: pd.DataFrame, indicator_id: str) -> pd.DataFrame:
    """Annual table: year-end value (or mean for flows/rates where documented) and YoY change."""
    cat = all_indicators()[indicator_id]
    s = series(obs, indicator_id)
    if s.empty:
        return pd.DataFrame()
    a = to_annual(s, cat["frequency"], "last")
    out = pd.DataFrame({"year": a.index.year, "year_end_value": a.to_numpy()})
    if cat["unit"] in ("PCT", "PCT_GDP"):
        out["change_pp"] = out["year_end_value"].diff()
    else:
        out["yoy_pct"] = 100 * (out["year_end_value"] / out["year_end_value"].shift(1) - 1)
        out.loc[out["year"].diff() != 1, "yoy_pct"] = np.nan
    return out


def linear_trend(s: pd.Series, per: str = "year") -> dict[str, float]:
    """Least-squares linear trend (scikit-learn) of a series against time.

    Returns the slope per year and R^2. Describes the average direction over the window only; it is
    not a forecast and says nothing about causes.
    """
    from sklearn.linear_model import LinearRegression

    s = s.dropna()
    if len(s) < 3:
        return {"slope_per_year": float("nan"), "r2": float("nan"), "n": len(s)}
    x = ((s.index - s.index[0]).days / 365.25).to_numpy().reshape(-1, 1)
    m = LinearRegression().fit(x, s.to_numpy())
    return {"slope_per_year": float(m.coef_[0]), "r2": float(m.score(x, s.to_numpy())), "n": len(s)}
