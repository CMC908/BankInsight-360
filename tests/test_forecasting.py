"""Forecasting and evaluation on SYNTHETIC series."""

import numpy as np
import pandas as pd
import pytest

from bankinsight.analytics.forecasting import (
    LABEL,
    InsufficientDataError,
    backtest,
    mae,
    rmse,
    run_forecast,
    smape,
    usable_segment,
)


def test_metrics():
    a, f = np.array([1.0, 2.0, 3.0]), np.array([1.0, 3.0, 5.0])
    assert mae(a, f) == pytest.approx(1.0)
    assert rmse(a, f) == pytest.approx(np.sqrt(5 / 3))
    assert smape([0.0], [0.0]) == 0.0 and smape([100.0], [0.0]) == pytest.approx(200.0)


def test_backtest_never_uses_future_data(synthetic_monthly_series):
    bt = backtest(synthetic_monthly_series, "M", 3, 4, models=["naive"])
    for _, r in bt.iterrows():
        assert r["origin"] < r["period_end"]
        # naive forecast equals the last value at the origin, which proves only past data were used
        assert r["forecast"] == pytest.approx(synthetic_monthly_series.loc[r["origin"]])


def test_run_forecast_outputs(synthetic_monthly_series):
    r = run_forecast(synthetic_monthly_series, "synthetic", "M", horizon=6, folds=4, min_obs=48)
    assert len(r.forecast) == 6 and (r.forecast["label"] == "estimate").all()
    assert (r.forecast["lower"] <= r.forecast["forecast"]).all() and (r.forecast["forecast"] <= r.forecast["upper"]).all()
    assert "naive" in r.metrics.index and r.chosen_model in r.metrics.index
    assert r.label == LABEL and "not an official" in r.label
    assert r.forecast["period_end"].iloc[0] == pd.Timestamp("2025-01-31")
    if r.beats_baseline:  # seasonal trending data: a model should beat the naive forecast
        assert r.metrics.loc[r.chosen_model, "rmse"] < r.metrics.loc["naive", "rmse"]


def test_short_series_refused(synthetic_monthly_series):
    with pytest.raises(InsufficientDataError):
        run_forecast(synthetic_monthly_series.iloc[:20], "synthetic", "M", min_obs=48)


def test_gap_limits_training_window(synthetic_monthly_series):
    s = synthetic_monthly_series.drop(synthetic_monthly_series.index[50])
    seg = usable_segment(s, "M")
    assert seg.index[0] == synthetic_monthly_series.index[51] and len(seg) == 69


def test_log_transform_positive_only(synthetic_monthly_series):
    r = run_forecast(synthetic_monthly_series, "synthetic", "M", transform="log", horizon=3, folds=3, min_obs=48)
    assert (r.forecast["forecast"] > 0).all()
    with pytest.raises(ValueError):
        run_forecast(synthetic_monthly_series - 200, "synthetic", "M", transform="log", min_obs=48)


def test_metrics_agree_with_scikit_learn():
    from sklearn.metrics import mean_absolute_error, mean_squared_error

    rng = np.random.default_rng(1)
    a, f = rng.normal(size=50), rng.normal(size=50)
    assert mae(a, f) == pytest.approx(mean_absolute_error(a, f))
    assert rmse(a, f) == pytest.approx(np.sqrt(mean_squared_error(a, f)))
