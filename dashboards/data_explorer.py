"""Browse every observation with its source, unit, quality flag and notes."""

import pandas as pd
import streamlit as st

from bankinsight.utils.configuration import all_indicators
from bankinsight.visualization.dashboard_data import load_data, load_json, require_data

obs, items, backend = load_data()
require_data(obs)
cat = all_indicators()
st.title("Data explorer")
st.caption(f"Reading from {backend}.")

cats = sorted({v["category"] for v in cat.values()})
c1, c2, c3 = st.columns(3)
chosen_cat = c1.multiselect("Category", cats, cats)
ids = sorted(i for i in obs["indicator_id"].unique() if cat.get(i, {}).get("category") in chosen_cat)
chosen = c2.multiselect("Indicators", ids, ids[:3], format_func=lambda i: f"{cat.get(i, {}).get('name', i)} [{i}]")
flags = c3.radio("Rows", ["Usable only", "Excluded only", "All"], horizontal=True)
d = obs[obs["indicator_id"].isin(chosen)] if chosen else obs.iloc[0:0]
if flags == "Usable only":
    d = d[d["quality_flag"] == "ok"]
elif flags == "Excluded only":
    d = d[d["quality_flag"] != "ok"]
yr = st.slider("Years", 1960, 2026, (2010, 2026))
d = d[(d["period_end"].dt.year >= yr[0]) & (d["period_end"].dt.year <= yr[1])].sort_values(["indicator_id", "period_end"])
st.write(f"{len(d):,} rows")
st.dataframe(d, hide_index=True, width="stretch")
st.download_button("Download selection (CSV)", d.to_csv(index=False).encode("utf-8-sig"), "bankinsight_selection.csv", "text/csv")

st.subheader("Indicator catalogue")
catdf = pd.DataFrame([{"id": k, "name": v["name"], "category": v["category"], "unit": v["unit"], "frequency": v["frequency"],
                       "source": v["source"], "status": v.get("status", "verified"),
                       "limitation": " ".join(str(v.get("limitation", "")).split())} for k, v in cat.items()])
st.dataframe(catdf, hide_index=True, width="stretch")

st.subheader("Availability of requested indicators")
av = load_json("availability.json")
if av:
    st.dataframe(pd.DataFrame(av.get("indicators", [])), hide_index=True, width="stretch")
    st.dataframe(pd.DataFrame(av.get("banks", [])), hide_index=True, width="stretch")
st.subheader("Validation issues")
from bankinsight.utils.configuration import path  # noqa: E402

f = path("processed") / "validation_issues.csv"
if f.exists():
    st.dataframe(pd.read_csv(f), hide_index=True, width="stretch")
