"""Banking-sector soundness from the IMF Financial Soundness Indicators (reported by the Bank of Zambia)."""

import pandas as pd
import streamlit as st

from bankinsight.analytics.financial_ratios import RATIOS
from bankinsight.processing.transformations import growth, series
from bankinsight.utils.configuration import all_indicators
from bankinsight.visualization import charts
from bankinsight.visualization.dashboard_data import load_data, require_data, source_footer
from bankinsight.visualization.financial_tables import format_value

obs, items, backend = load_data()
require_data(obs)
cat = all_indicators()
st.title("Banking sector")
st.caption("Quarterly balance-sheet and income data for deposit takers (IMF FSI database, reported by the Bank of Zambia). "
           "Ratios are computed by BankInsight 360 with the IMF FSI Guide formulas below.")

c1, c2 = st.columns([1, 3])
start_year = c1.slider("From year", 2008, 2026, 2015)
start = pd.Timestamp(start_year, 1, 1)

st.subheader("Size of the sector")
amounts = ["fsi_total_assets", "fsi_gross_loans", "fsi_customer_deposits"]
st.plotly_chart(charts.line_chart(obs, amounts, "Total assets, gross loans and customer deposits (K billion)",
                                  scale=1e9, ytitle="K billion", start=start), width="stretch")
g = pd.DataFrame({cat[i]["name"]: growth(series(obs, i), "Q", "yoy") for i in amounts})
g = g[g.index >= start].dropna(how="all")
gq = pd.DataFrame({cat[i]["name"]: growth(series(obs, i), "Q", "qoq") for i in amounts})
gq = gq[gq.index >= start].dropna(how="all")
t1, t2 = st.tabs(["Year-on-year growth (%)", "Quarter-on-quarter growth (%)"])
t1.dataframe(g.sort_index(ascending=False).round(1).rename(index=lambda d: str(pd.Period(d, "Q"))), width="stretch")
t2.dataframe(gq.sort_index(ascending=False).round(1).rename(index=lambda d: str(pd.Period(d, "Q"))), width="stretch")
st.caption("Growth compares each quarter with the same quarter one year earlier (YoY) or the previous quarter (QoQ), "
           "matched by date. Kwacha amounts are nominal: part of the growth reflects inflation and kwacha depreciation "
           "(foreign-currency balances are converted at the period-end rate).")

st.subheader("Soundness ratios")
groups = {"Asset quality": ["npl_ratio", "fx_loans_share"],
          "Capital": ["capital_adequacy_ratio", "tier1_ratio"],
          "Earnings": ["return_on_assets", "return_on_equity", "cost_to_income", "nii_share"],
          "Liquidity": ["liquid_assets_to_total_assets", "liquid_assets_to_st_liabilities", "loans_to_deposits"]}
tabs = st.tabs(list(groups))
for tab, (name, ids) in zip(tabs, groups.items(), strict=True):
    with tab:
        st.plotly_chart(charts.line_chart(obs, ids, f"{name} (%)", start=start), width="stretch")
        rows = []
        for i in ids:
            s = series(obs, i)
            if s.empty:
                continue
            num, den = RATIOS.get(i, ("", ""))
            rows.append({"Ratio": cat[i]["name"], "Latest": format_value(s.iloc[-1], "PCT"),
                         "Quarter": str(pd.Period(s.index[-1], "Q")),
                         "One year earlier": format_value(s.get(s.index[-1] - pd.offsets.QuarterEnd(4), float("nan")), "PCT"),
                         "Formula": cat[i].get("formula", ""), "Inputs": f"{num} / {den}"})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
st.info("The computed NPL ratio is cross-checked against the World Bank series (FB.AST.NPER.ZS) on the Executive page.")
source_footer(amounts + [i for ids in groups.values() for i in ids] + list({v for p in RATIOS.values() for v in p}), backend)
