"""Forecasts with backtests against a naive baseline. All forecasts are statistical estimates."""

import pandas as pd
import streamlit as st

from bankinsight.analytics.forecasting import LABEL, MODELS, InsufficientDataError, run_forecast
from bankinsight.processing.transformations import series
from bankinsight.utils.configuration import all_indicators, settings
from bankinsight.visualization import charts
from bankinsight.visualization.dashboard_data import load_data, require_data

obs, items, backend = load_data()
require_data(obs)
cat = all_indicators()
cfg = settings()["forecasting"]
st.title("Forecasting")
st.error(LABEL)

cands = {c["id"]: c for c in cfg["candidates"]}
cid = st.selectbox("Series", list(cands), format_func=lambda k: cat[cands[k]["indicator"]]["name"])
c = cands[cid]
ind = c["indicator"]
freq = cat[ind]["frequency"]
col1, col2, col3 = st.columns(3)
horizon = col1.number_input("Horizon (periods)", 1, cfg["horizon"][freq] * 2, cfg["horizon"][freq])
folds = col2.number_input("Backtest folds", 3, 12, cfg["backtest_folds"])
level = col3.select_slider("Interval level", [0.5, 0.8, 0.9], cfg["interval_level"])
s = series(obs, ind)
s = s[s.index >= pd.Timestamp(c.get("start", "1900-01-01"))]


@st.cache_data(show_spinner="Backtesting models...")
def _run(ind: str, n: int, last: str, horizon: int, folds: int, level: float, transform: str | None):
    return run_forecast(s, ind, freq, transform=transform, horizon=horizon, folds=folds, level=level)


try:
    r = _run(ind, len(s), str(s.index.max()), int(horizon), int(folds), float(level), c.get("transform"))
except InsufficientDataError as exc:
    st.warning(f"Not forecast: {exc}. A minimum of {cfg['min_observations'][freq]} consecutive observations is required.")
    st.stop()

unit = cat[ind]["unit"]
scale, ytitle = (1e9, "K billion") if unit == "ZMW" else (1.0, charts.unit_label(ind))
hist = s[s.index >= s.index.max() - pd.DateOffset(years=8)]
st.plotly_chart(charts.forecast_chart(hist, r.forecast, f"{cat[ind]['name']}: forecast (estimate)", ytitle,
                                      f"Model: {r.chosen_model}. Training window {r.train_start} to {r.train_end} "
                                      f"({r.n_obs} observations). Not an official projection.", scale, level),
                width="stretch")
if r.beats_baseline:
    st.success(f"{r.chosen_model} had a lower backtest RMSE than the naive baseline.")
else:
    st.warning("No model beat the naive (last value) baseline in backtesting, so the naive forecast is shown.")
for n in r.notes:
    st.caption(n)

st.subheader("Backtest results (rolling origin)")
st.caption(f"Each fold trains only on data before the forecast origin, forecasts {horizon} periods and compares with what "
           "happened. MAE and RMSE are in the series' unit; sMAPE in percent. Models: " + ", ".join(MODELS))
m = r.metrics.copy()
if unit == "ZMW":
    m[["mae", "rmse"]] = m[["mae", "rmse"]] / 1e9
    st.caption("MAE and RMSE shown in K billion.")
m["vs_naive_rmse"] = (m["rmse"] / m.loc["naive", "rmse"]).round(3)
st.dataframe(m.round(3), width="stretch")
fc = r.forecast.copy()
fc["period_end"] = fc["period_end"].dt.strftime("%Y-%m")
st.dataframe(fc, hide_index=True, width="stretch")
st.download_button("Download forecast (CSV)", fc.to_csv(index=False).encode("utf-8-sig"), f"{cid}_forecast_estimate.csv",
                   "text/csv")
