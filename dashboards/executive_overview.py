"""Executive overview: headline KPIs, each with its own period and source."""

import pandas as pd
import streamlit as st

from bankinsight.analytics.banking_indicators import EXECUTIVE_KPIS, kpi
from bankinsight.visualization import charts
from bankinsight.visualization.dashboard_data import (
    kpi_metric,
    last_update_caption,
    load_data,
    load_json,
    require_data,
    source_footer,
)

obs, items, backend = load_data()
require_data(obs)
st.title("Zambia banking at a glance")
st.caption("Each figure shows its own latest period: sources publish at different frequencies and with different lags. "
           "Changes are year-on-year (percent for amounts, percentage points for rates) unless stated.")
last_update_caption()

kpis = [kpi(obs, i, h) for i, h in EXECUTIVE_KPIS]
for row in range(0, len(kpis), 4):
    cols = st.columns(4)
    for c, k in zip(cols, kpis[row:row + 4], strict=False):
        kpi_metric(c, k)

st.divider()
left, right = st.columns(2)
start = pd.Timestamp("2015-01-01")
left.plotly_chart(charts.line_chart(obs, ["npl_ratio", "capital_adequacy_ratio"], "Asset quality and capital (%)",
                                    start=start), width="stretch")
right.plotly_chart(charts.line_chart(obs, ["cpi_inflation_yoy", "policy_rate_month_end"],
                                     "Inflation and policy rate (%)", start=pd.Timestamp("2019-01-01")), width="stretch")

checks = load_json("cross_checks.json").get("checks", [])
if checks:
    st.subheader("Data quality checks")
    st.caption("Independent sources compared for the same quantity. A failure is reported, never hidden.")
    st.dataframe(pd.DataFrame([{"Check": c["check"], "Periods compared": c["compared"],
                                "Within tolerance": c.get("within_tolerance"), "Max difference": c["max_abs_difference"],
                                "Unit": c["unit"], "Passed": "yes" if c["passed"] else "no",
                                "Outside tolerance": ", ".join(f"{k}: {v}" for k, v in c.get("outside_tolerance", {}).items()),
                                "Note": c["detail"]} for c in checks]), hide_index=True, width="stretch")
source_footer([i for i, _ in EXECUTIVE_KPIS], backend)
