"""Digital payments: mobile money and digital banking from the IMF Financial Access Survey (annual)."""

import pandas as pd
import streamlit as st

from bankinsight.processing.transformations import series
from bankinsight.visualization import charts
from bankinsight.visualization.dashboard_data import load_data, require_data, source_footer
from bankinsight.visualization.financial_tables import format_value

obs, items, backend = load_data()
require_data(obs)
st.title("Digital payments")
st.caption("Annual data reported by the Bank of Zambia to the IMF Financial Access Survey. Values are nominal kwacha; "
           "monthly or provider-level data are not published in machine-readable form.")

ids = ["fas_mm_accounts_registered", "fas_mm_accounts_active", "fas_mm_transactions", "fas_mm_transaction_value",
       "fas_mm_transaction_value_gdp", "fas_mm_balances", "fas_mm_agents_active", "fas_digital_banking_transactions",
       "fas_digital_banking_value", "fas_mm_accounts_active_per_1000"]
cols = st.columns(4)
from bankinsight.utils.configuration import all_indicators  # noqa: E402

cat = all_indicators()
for c, i in zip(cols, ["fas_mm_accounts_active", "fas_mm_transaction_value", "fas_mm_transaction_value_gdp",
                       "fas_mm_agents_active"], strict=True):
    s = series(obs, i)
    if not s.empty:
        c.metric(cat[i]["name"][:40], format_value(s.iloc[-1], cat[i]["unit"]),
                 help=f"{cat[i]['name']} ({s.index[-1].year})")
        c.caption(f"{s.index[-1].year} · IMF FAS")

c1, c2 = st.columns(2)
c1.plotly_chart(charts.line_chart(obs, ["fas_mm_accounts_registered", "fas_mm_accounts_active"],
                                  "Mobile money accounts (number)"), width="stretch")
c2.plotly_chart(charts.line_chart(obs, ["fas_mm_transaction_value", "fas_digital_banking_value"],
                                  "Value of mobile money and digital banking transactions (K billion)", 1e9, "K billion"),
                width="stretch")
c3, c4 = st.columns(2)
c3.plotly_chart(charts.line_chart(obs, ["fas_mm_transactions", "fas_digital_banking_transactions"],
                                  "Number of transactions"), width="stretch")
c4.plotly_chart(charts.line_chart(obs, ["fas_mm_transaction_value_gdp"], "Mobile money transaction value (% of GDP)"),
                width="stretch")
tbl = pd.DataFrame({cat[i]["name"]: series(obs, i) for i in ids if not series(obs, i).empty})
tbl.index = tbl.index.year
st.dataframe(tbl.sort_index(ascending=False), width="stretch")
source_footer(ids, backend)
