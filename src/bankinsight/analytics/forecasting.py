"""Forecasting with honest evaluation.

All forecasts produced here are STATISTICAL ESTIMATES made by BankInsight 360. They are not Bank of
Zambia, ZamStats or IMF projections and must not be presented as such.

Method:
1. A series is eligible only with at least ``min_observations`` consecutive observations (settings).
   Gaps are never filled: the longest gap-free trailing segment is used.
2. Candidate models: naive (last value), seasonal naive (monthly/quarterly), moving average, simple /
   Holt exponential smoothing, ARIMA(1,1,0)/(0,1,1) and SARIMA(0,1,1)(0,1,1)s for monthly/quarterly data.
3. Rolling-origin backtest: for k folds, train on data up to origin t (chronological split, no future
   data), forecast h steps, compare with actual values. Metrics: MAE, RMSE, sMAPE.
4. The model with the lowest backtest RMSE is chosen only if it beats the naive baseline; otherwise the
   naive forecast is reported and the result says so.
5. Prediction intervals: point forecast +/- the interval_level quantile (default 80%) of the absolute
   backtest errors at each horizon step (relative errors for log-transformed series).
"""

from __future__ import annotations

import warnings
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

from bankinsight.processing.transformations import full_index
from bankinsight.utils.configuration import settings

LABEL = ("Statistical estimate by BankInsight 360 - not an official Bank of Zambia, ZamStats or IMF "
         "projection. Intervals show model uncertainty only.")
SEASON = {"M": 12, "Q": 4, "A": 1}


class InsufficientDataError(ValueError):
    """Series too short for a reliable forecast."""


# ------------------------------------------------------------------------------------- metrics
def mae(a: np.ndarray, f: np.ndarray) -> float:
    return float(np.mean(np.abs(np.asarray(a) - np.asarray(f))))


def rmse(a: np.ndarray, f: np.ndarray) -> float:
    return float(np.sqrt(np.mean((np.asarray(a) - np.asarray(f)) ** 2)))


def smape(a: np.ndarray, f: np.ndarray) -> float:
    """Symmetric MAPE in percent (0-200). Pairs where both values are 0 count as 0 error."""
    a, f = np.asarray(a, float), np.asarray(f, float)
    den = np.abs(a) + np.abs(f)
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.where(den == 0, 0.0, 2 * np.abs(f - a) / den)
    return float(100 * np.mean(r))


# -------------------------------------------------------------------------------------- models
def _naive(y: np.ndarray, h: int, freq: str) -> np.ndarray:
    return np.repeat(y[-1], h)


def _seasonal_naive(y: np.ndarray, h: int, freq: str) -> np.ndarray:
    m = SEASON[freq]
    if m <= 1 or len(y) < m:
        raise ValueError("no seasonality")
    return np.array([y[len(y) - m + (i % m)] for i in range(h)])


def _moving_average(y: np.ndarray, h: int, freq: str) -> np.ndarray:
    w = {"M": 6, "Q": 4, "A": 3}[freq]
    return np.repeat(np.mean(y[-w:]), h)


def _ses(y: np.ndarray, h: int, freq: str) -> np.ndarray:
    from statsmodels.tsa.holtwinters import SimpleExpSmoothing
    return SimpleExpSmoothing(y, initialization_method="estimated").fit().forecast(h)


def _holt(y: np.ndarray, h: int, freq: str) -> np.ndarray:
    from statsmodels.tsa.holtwinters import ExponentialSmoothing
    return ExponentialSmoothing(y, trend="add", damped_trend=True, initialization_method="estimated").fit().forecast(h)


def _arima(order: tuple[int, int, int], seasonal: bool = False) -> Callable[[np.ndarray, int, str], np.ndarray]:
    def fit(y: np.ndarray, h: int, freq: str) -> np.ndarray:
        from statsmodels.tsa.arima.model import ARIMA
        m = SEASON[freq]
        so = (0, 1, 1, m) if seasonal and m > 1 else (0, 0, 0, 0)
        if seasonal and (m <= 1 or len(y) < 3 * m):
            raise ValueError("not enough data for seasonal model")
        return ARIMA(y, order=order, seasonal_order=so).fit().forecast(h)
    return fit


MODELS: dict[str, Callable[[np.ndarray, int, str], np.ndarray]] = {
    "naive": _naive,
    "seasonal_naive": _seasonal_naive,
    "moving_average": _moving_average,
    "simple_exp_smoothing": _ses,
    "holt_damped": _holt,
    "arima_110": _arima((1, 1, 0)),
    "arima_011": _arima((0, 1, 1)),
    "sarima_011_011": _arima((0, 1, 1), seasonal=True),
}
BASELINE = "naive"


def forecast_model(name: str, y: np.ndarray, h: int, freq: str) -> np.ndarray:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        out = np.asarray(MODELS[name](np.asarray(y, float), h, freq), float)
    if out.shape != (h,) or not np.all(np.isfinite(out)):
        raise ValueError(f"{name} produced invalid forecasts")
    return out


# ------------------------------------------------------------------------------------ backtest
def usable_segment(s: pd.Series, freq: str) -> pd.Series:
    """Longest trailing run of consecutive periods (no gaps are filled)."""
    s = s.dropna().sort_index()
    if s.empty or freq not in ("M", "Q", "A"):
        return s
    full = s.reindex(full_index(s, freq))
    missing = np.where(full.isna().to_numpy())[0]
    start = missing[-1] + 1 if len(missing) else 0
    return full.iloc[start:]


@dataclass
class ForecastResult:
    indicator_id: str
    frequency: str
    transform: str | None
    n_obs: int
    train_start: str
    train_end: str
    horizon: int
    chosen_model: str
    beats_baseline: bool
    metrics: pd.DataFrame
    backtest: pd.DataFrame
    forecast: pd.DataFrame
    notes: list[str] = field(default_factory=list)
    label: str = LABEL

    def summary(self) -> dict[str, Any]:
        best = self.metrics.loc[self.chosen_model]
        base = self.metrics.loc[BASELINE]
        return {"indicator_id": self.indicator_id, "frequency": self.frequency, "n_obs": self.n_obs,
                "train": f"{self.train_start} to {self.train_end}", "horizon": self.horizon,
                "chosen_model": self.chosen_model, "beats_baseline": self.beats_baseline,
                "rmse": round(float(best["rmse"]), 4), "baseline_rmse": round(float(base["rmse"]), 4),
                "mae": round(float(best["mae"]), 4), "smape": round(float(best["smape"]), 2),
                "notes": self.notes, "label": self.label}


def backtest(y: pd.Series, freq: str, horizon: int, folds: int, models: list[str] | None = None,
             transform: str | None = None) -> pd.DataFrame:
    """Rolling-origin evaluation. Returns one row per (model, fold, step) with actual and forecast
    on the ORIGINAL scale (log transforms are inverted before scoring)."""
    models = models or list(MODELS)
    vals = y.to_numpy(float)
    work = np.log(vals) if transform == "log" else vals
    n = len(vals)
    origins = [n - horizon - k for k in range(folds)][::-1]
    rows = []
    for fold, t in enumerate(origins):
        if t < max(8, SEASON[freq] * 2):
            continue
        for name in models:
            try:
                f = forecast_model(name, work[:t], horizon, freq)
            except Exception:  # noqa: BLE001 - a model that cannot fit this fold is skipped and reported
                continue
            if transform == "log":
                f = np.exp(f)
            for step in range(horizon):
                rows.append({"model": name, "fold": fold, "origin": y.index[t - 1], "step": step + 1,
                             "period_end": y.index[t + step], "actual": vals[t + step], "forecast": f[step]})
    return pd.DataFrame(rows)


def score(bt: pd.DataFrame) -> pd.DataFrame:
    g = bt.groupby("model")
    folds_total = bt["fold"].nunique()
    m = pd.DataFrame({
        "mae": g.apply(lambda d: mae(d["actual"], d["forecast"])),
        "rmse": g.apply(lambda d: rmse(d["actual"], d["forecast"])),
        "smape": g.apply(lambda d: smape(d["actual"], d["forecast"])),
        "folds": g["fold"].nunique(),
    })
    return m[m["folds"] == folds_total].sort_values("rmse")


def run_forecast(s: pd.Series, indicator_id: str, freq: str, transform: str | None = None,
                 horizon: int | None = None, folds: int | None = None, level: float | None = None,
                 min_obs: int | None = None) -> ForecastResult:
    cfg = settings()["forecasting"]
    horizon = horizon or cfg["horizon"][freq]
    folds = folds or cfg["backtest_folds"]
    level = level or cfg["interval_level"]
    min_obs = min_obs or cfg["min_observations"][freq]
    notes: list[str] = []
    seg = usable_segment(s, freq)
    if len(seg) < len(s.dropna()):
        notes.append(f"Used the last {len(seg)} consecutive observations; earlier data are separated by a gap.")
    if len(seg) < min_obs:
        raise InsufficientDataError(f"{indicator_id}: {len(seg)} consecutive observations, at least {min_obs} needed")
    if transform == "log" and (seg <= 0).any():
        raise ValueError("log transform needs positive values")

    bt = backtest(seg, freq, horizon, folds, transform=transform)
    metrics = score(bt)
    if BASELINE not in metrics.index:
        raise InsufficientDataError("baseline could not be evaluated")
    best = metrics.index[0]
    beats = bool(best != BASELINE and metrics.loc[best, "rmse"] < metrics.loc[BASELINE, "rmse"])
    chosen = best if beats else BASELINE
    if beats:
        gain = 1 - metrics.loc[best, "rmse"] / metrics.loc[BASELINE, "rmse"]
        if gain < 0.10:
            notes.append(f"{best} improves on the naive baseline by only {gain:.0%} in RMSE over {folds} folds; with this "
                         "few folds and several candidate models the advantage may be chance.")
    if not beats:
        notes.append("No model beat the naive (last value) baseline in backtesting; the naive forecast is shown.")

    work = np.log(seg.to_numpy(float)) if transform == "log" else seg.to_numpy(float)
    point = forecast_model(chosen, work, horizon, freq)
    if transform == "log":
        point = np.exp(point)
    # Empirical intervals: point +/- the level-quantile of absolute backtest errors at each step (relative errors
    # for log series). Symmetric, so the interval always contains the point forecast even when a few folds
    # happen to err in one direction.
    e = bt[bt["model"] == chosen]
    lo, hi = [], []
    for step in range(1, horizon + 1):
        es = e[e["step"] == step]
        if es.empty:
            lo.append(np.nan)
            hi.append(np.nan)
            continue
        if transform == "log":
            q = float(np.quantile(np.abs(np.log(es["actual"] / es["forecast"])), level))
            lo.append(point[step - 1] * np.exp(-q))
            hi.append(point[step - 1] * np.exp(q))
        else:
            q = float(np.quantile(np.abs(es["actual"] - es["forecast"]), level))
            lo.append(point[step - 1] - q)
            hi.append(point[step - 1] + q)
    notes.append(f"{int(level * 100)}% intervals use the absolute errors of {folds} backtest folds; with few folds "
                 "they are rough and likely too narrow.")
    rule = {"M": "ME", "Q": "QE-DEC", "A": "YE-DEC"}[freq]
    idx = pd.date_range(seg.index[-1], periods=horizon + 1, freq=rule)[1:]
    fc = pd.DataFrame({"period_end": idx, "forecast": point, "lower": lo, "upper": hi, "model": chosen,
                       "label": "estimate"})
    fmt = "%Y-%m" if freq != "A" else "%Y"
    return ForecastResult(indicator_id, freq, transform, len(seg), seg.index[0].strftime(fmt),
                          seg.index[-1].strftime(fmt), horizon, chosen, beats, metrics, bt, fc, notes)
