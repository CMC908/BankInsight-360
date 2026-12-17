"""Macroeconomic context: inflation, exchange rates, interest rates, GDP; correlations with caveats."""

import pandas as pd
import streamlit as st

from bankinsight.analytics.trend_analysis import CORRELATION_CAVEAT, align_monthly, correlation, rolling
from bankinsight.utils.configuration import all_indicators
from bankinsight.visualization import charts
from bankinsight.visualization.dashboard_data import load_data, require_data, source_footer

obs, items, backend = load_data()
require_data(obs)
cat = all_indicators()
st.title("Macroeconomic context")
start = pd.Timestamp(st.slider("From year", 2000, 2026, 2015), 1, 1)

t1, t2, t3, t4 = st.tabs(["Inflation", "Exchange rate", "Interest rates", "Growth"])
with t1:
    st.plotly_chart(charts.line_chart(obs, ["cpi_inflation_yoy", "cpi_food_inflation_yoy", "zamstats_inflation"],
                                      "Annual CPI inflation (%)", start=start), width="stretch")
    st.caption("IMF CPI (ZamStats data) and figures extracted from ZamStats releases; they agree to 0.1 pp where both exist.")
with t2:
    w = st.select_slider("Rolling average window (months)", [3, 6, 12], 12)
    r = rolling(obs, "xr_zmw_usd_avg", w)
    r = r[r.index >= start]
    fig = charts.go.Figure([charts.go.Scatter(x=r.index, y=r["value"], name="ZMW per USD, monthly average"),
                            charts.go.Scatter(x=r.index, y=r[f"rolling_{w}"], name=f"{w}-month rolling average",
                                              line={"dash": "dot"})])
    st.plotly_chart(charts._layout(fig, "Kwacha per US dollar", "ZMW per USD", "Source: IMF International Financial Statistics "
                                   "(ER). Values from 2013 are in rebased kwacha."), width="stretch")
    st.plotly_chart(charts.line_chart(obs, ["boz_zmw_usd_daily"], "BoZ daily reference rate (recent fixings only)"),
                    width="stretch")
with t3:
    st.plotly_chart(charts.line_chart(obs, ["boz_policy_rate", "boz_olf_rate", "imf_tbill_yield", "imf_deposit_rate"],
                                      "Policy and market rates (%)", start=start), width="stretch")
    st.plotly_chart(charts.line_chart(obs, ["real_policy_rate"], "Real policy rate: policy rate minus CPI inflation (pp)",
                                      start=start), width="stretch")
    st.caption("Policy rate: Bank of Zambia decisions (step line). The IMF lending-rate series is excluded (implausible "
               "values); see Data explorer > excluded rows.")
with t4:
    st.plotly_chart(charts.line_chart(obs, ["wb_gdp_growth"], "Real GDP growth (%)", start=start), width="stretch")

st.subheader("How series moved together")
st.warning(CORRELATION_CAVEAT)
choices = ["cpi_inflation_yoy", "xr_zmw_usd_avg", "policy_rate_month_end", "odc_private_credit", "odc_deposits",
           "npl_ratio", "imf_tbill_yield", "fsi_total_assets"]
sel = st.multiselect("Indicators", choices, choices[:6], format_func=lambda i: cat[i]["name"])
mode = st.radio("Compare", ["Year-on-year changes (recommended)", "Levels"], horizontal=True)
if len(sel) >= 2:
    panel = align_monthly(obs, sel, "yoy" if mode.startswith("Year") else "level")
    panel = panel[panel.index >= start]
    corr, pairs = correlation(panel)
    st.plotly_chart(charts.heatmap(corr, "Pearson correlation", f"Period from {start.year}; pairs need 12+ overlapping "
                                   "periods. Quarterly series use quarter-end months only."), width="stretch")
    with st.expander("Number of overlapping periods per pair"):
        st.dataframe(pairs, width="stretch")
source_footer(["cpi_inflation_yoy", "cpi_food_inflation_yoy", "zamstats_inflation", "xr_zmw_usd_avg", "boz_zmw_usd_daily",
               "boz_policy_rate", "boz_olf_rate", "imf_tbill_yield", "imf_deposit_rate", "real_policy_rate", "wb_gdp_growth"],
              backend)
