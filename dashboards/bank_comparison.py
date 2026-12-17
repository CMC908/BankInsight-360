"""Bank comparison from published financial statements, with comparability warnings."""

import pandas as pd
import streamlit as st

from bankinsight.analytics.comparative_analysis import COMPARABILITY_WARNING, RATIO_DEFS, comparison_table, growth_table
from bankinsight.utils.configuration import read_yaml
from bankinsight.visualization import charts
from bankinsight.visualization.dashboard_data import load_data
from bankinsight.visualization.financial_tables import format_zmw

obs, items, backend = load_data()
st.title("Bank comparison")
st.error(COMPARABILITY_WARNING)
if items is None or items.empty:
    st.info("No bank statements loaded. Run scripts/update_data.py.")
    st.stop()

items = items.copy()
items["period_end"] = items["period_end"].astype(str).str[:10]
t = comparison_table(items, "2024-12-31")
basis_label = {"boz_s92_regulatory": "BoZ s.92 statement (regulatory, unaudited)",
               "ifrs_audited_summary": "Abridged audited IFRS results", "ifrs_annual_report": "IFRS annual report"}
show = pd.DataFrame({
    "Bank": t["bank_name"], "Statement": t["basis"].map(basis_label), "Entity": t["entity"],
    "Total assets": t.get("total_assets", pd.Series(dtype=float)).map(lambda v: format_zmw(v * 1000) if pd.notna(v) else "n/a"),
    "Customer deposits": t.get("customer_deposits").map(lambda v: format_zmw(v * 1000) if pd.notna(v) else "n/a"),
    "Net loans": t.get("net_loans").map(lambda v: format_zmw(v * 1000) if pd.notna(v) else "n/a"),
    "Profit after tax": t.get("profit_after_tax").map(lambda v: format_zmw(v * 1000) if pd.notna(v) else "n/a"),
})
st.subheader("Figures at 31 December 2024 (alphabetical, not a ranking)")
st.dataframe(show.sort_values("Bank"), hide_index=True, width="stretch")

st.subheader("Normalised ratios")
st.caption("Ratios use each bank's own figures so that size does not dominate. "
           + " ".join(f"{k}: {v[2]}." for k, v in RATIO_DEFS.items()))
metric = st.selectbox("Ratio", list(RATIO_DEFS), format_func=lambda k: RATIO_DEFS[k][2])
d = t[["bank_name", "basis", metric]].dropna().sort_values("bank_name")
if d.empty:
    st.info("No bank in the sample publishes the inputs for this ratio.")
else:
    st.plotly_chart(charts.bar_chart(d, "bank_name", metric, RATIO_DEFS[metric][2] + " (%)", "%",
                                     "Sources: bank statements listed below. Different statement types; see warning above."),
                    width="stretch")
    st.caption(f"{len(d)} of {len(t)} banks publish both inputs. Banks without them are left out, not shown as zero.")

st.subheader("Growth 2023 to 2024")
field = st.selectbox("Item", ["total_assets", "customer_deposits", "net_loans", "profit_after_tax"])
gt = growth_table(items, field)
if gt.empty:
    st.info("Only banks that publish both years appear here (the s.92 quarterly statements give one date).")
else:
    st.dataframe(gt.assign(start=gt["start"].map(lambda v: format_zmw(v * 1000)), end=gt["end"].map(lambda v: format_zmw(v * 1000)),
                           growth_pct=gt["growth_pct"].round(1)), hide_index=True, width="stretch")

st.subheader("Evidence")
st.caption("Every figure is extracted from the PDF line quoted here and compared with a manual check "
           "(data/external/bank_report_verification.csv).")
ev = items[["bank_name", "period_end", "field", "value", "unit", "page", "evidence", "verified", "source_url"]]
st.dataframe(ev, hide_index=True, width="stretch")
unavailable = read_yaml("bank_reports.yaml").get("unavailable", [])
for u in unavailable:
    st.caption(f"Not included - {u['bank_name']}: {u['reason']}")
