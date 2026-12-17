"""Credit and deposits: monthly monetary statistics (other depository corporations) and annual FAS data."""

import pandas as pd
import streamlit as st

from bankinsight.analytics.trend_analysis import linear_trend, yoy_table
from bankinsight.processing.transformations import growth, series
from bankinsight.utils.configuration import all_indicators
from bankinsight.visualization import charts
from bankinsight.visualization.dashboard_data import load_data, require_data, source_footer

obs, items, backend = load_data()
require_data(obs)
cat = all_indicators()
st.title("Credit and deposits")
st.caption("Monthly balance sheet of other depository corporations (commercial banks and other deposit takers) from the "
           "IMF Monetary and Financial Statistics, compiled by the Bank of Zambia.")
start = pd.Timestamp(st.slider("From year", 2005, 2026, 2015), 1, 1)

c1, c2 = st.columns(2)
c1.plotly_chart(charts.line_chart(obs, ["odc_private_credit", "odc_government_claims"],
                                  "Claims on the private sector and on central government (K billion)", 1e9, "K billion", start),
                width="stretch")
c2.plotly_chart(charts.line_chart(obs, ["odc_transferable_deposits", "odc_other_deposits", "odc_deposits"],
                                  "Deposits (K billion)", 1e9, "K billion", start), width="stretch")

g = pd.DataFrame({"Private-sector credit": growth(series(obs, "odc_private_credit"), "M", "yoy"),
                  "Deposits": growth(series(obs, "odc_deposits"), "M", "yoy"),
                  "CPI inflation": series(obs, "cpi_inflation_yoy")})
g = g[g.index >= start]
fig = charts.go.Figure()
for i, col in enumerate(g.columns):
    fig.add_trace(charts.go.Scatter(x=g.index, y=g[col], name=col, line={"color": charts.PALETTE[i]}))
st.plotly_chart(charts._layout(fig, "Year-on-year growth vs inflation (%)", "%",
                               "Source: IMF MFS (BoZ data), IMF CPI. Nominal growth above inflation means real growth."),
                width="stretch")

c3, c4 = st.columns(2)
c3.plotly_chart(charts.line_chart(obs, ["private_credit_to_deposits"], "Private-sector credit / deposits (%)", start=start),
                width="stretch")
c4.plotly_chart(charts.line_chart(obs, ["fas_bank_deposits_gdp", "fas_bank_loans_gdp"],
                                  "Commercial-bank deposits and loans (% of GDP, annual)"), width="stretch")

st.subheader("Annual summary")
sel = st.selectbox("Series", ["odc_private_credit", "odc_deposits", "odc_government_claims"],
                   format_func=lambda i: cat[i]["name"])
t = yoy_table(obs, sel)
if not t.empty:
    t["year_end_value"] = (t["year_end_value"] / 1e9).round(2)
    st.dataframe(t.rename(columns={"year_end_value": "December value (K bn)", "yoy_pct": "YoY %"}).round(1),
                 hide_index=True, width="stretch")
    ratio = series(obs, "private_credit_to_deposits")
    lt = linear_trend(ratio[ratio.index >= start])
    if lt["n"] >= 3:
        st.caption(f"Credit/deposit ratio since {start.year}: linear trend {lt['slope_per_year']:+.2f} pp per year "
                   f"(R² {lt['r2']:.2f}, {lt['n']} months). Describes the average direction only; not a forecast.")
source_footer(["odc_private_credit", "odc_government_claims", "odc_transferable_deposits", "odc_other_deposits",
               "odc_deposits", "private_credit_to_deposits", "fas_bank_deposits_gdp", "fas_bank_loans_gdp", "cpi_inflation_yoy"],
              backend)
