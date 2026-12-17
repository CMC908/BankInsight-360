"""Financial inclusion: World Bank Global Findex (survey years only) and IMF Financial Access Survey."""

import pandas as pd
import streamlit as st

from bankinsight.processing.transformations import series
from bankinsight.utils.configuration import all_indicators
from bankinsight.visualization import charts
from bankinsight.visualization.dashboard_data import load_data, require_data, source_footer

obs, items, backend = load_data()
require_data(obs)
cat = all_indicators()
st.title("Financial inclusion")
st.warning("Breakdowns are shown only where the source publishes them. Global Findex gives national figures by sex, "
           "income, age and education for survey years (2011, 2014, 2017, 2021, 2024). No provincial or district "
           "figures are published in these sources, so none are shown.")

groups = [i for i in cat if i.startswith("wb_account_ownership")]


def group_label(i: str) -> str:
    g = cat[i].get("group")
    return f"{g['dimension']}: {g['value']}" if isinstance(g, dict) else "all adults"


latest = []
for i in groups:
    s = series(obs, i)
    if not s.empty:
        latest.append({"Group": group_label(i), "Dimension": (cat[i].get("group") or {}).get("dimension", "total"), "indicator_id": i, "Year": s.index[-1].year,
                       "Account ownership (% age 15+)": round(float(s.iloc[-1]), 1)})
missing = [group_label(i) for i in groups if series(obs, i).empty]
if latest:
    d = pd.DataFrame(latest)
    st.plotly_chart(charts.bar_chart(d, "Group", "Account ownership (% age 15+)",
                                     "Account ownership by group, latest Findex survey (%)", "% of adults",
                                     "Source: World Bank Global Findex via WDI (FX.OWN.TOTL.*). Survey estimates with sampling error."),
                    width="stretch")
if missing:
    st.caption("Not available in this update (World Bank API did not return them): " + ", ".join(missing))

c1, c2 = st.columns(2)
c1.plotly_chart(charts.line_chart(obs, [i for i in ["wb_account_ownership", "wb_account_ownership_female",
                                                    "wb_account_ownership_male"] if not series(obs, i).empty] or ["wb_account_ownership"],
                                  "Account ownership over survey years (%)"), width="stretch")
c2.plotly_chart(charts.line_chart(obs, ["fas_depositors_per_1000", "fas_borrowers_per_1000"],
                                  "Depositors and borrowers at commercial banks (per 1,000 adults)"), width="stretch")
c3, c4 = st.columns(2)
c3.plotly_chart(charts.line_chart(obs, ["fas_branches_per_100k", "fas_atms_per_100k"],
                                  "Bank branches and ATMs (per 100,000 adults)"), width="stretch")
c4.plotly_chart(charts.line_chart(obs, ["fas_bank_agents", "fas_commercial_banks"], "Bank agents and number of commercial banks"),
                width="stretch")
st.caption("Note: bank agents and number of banks are counts on one axis; read values from the hover labels.")
source_footer(groups + ["fas_depositors_per_1000", "fas_borrowers_per_1000", "fas_branches_per_100k", "fas_atms_per_100k",
                        "fas_bank_agents", "fas_commercial_banks"], backend)
