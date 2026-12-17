"""BankInsight 360 - Zambia Banking Intelligence and Financial Analytics Platform.

Run:  streamlit run app.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import streamlit as st  # noqa: E402

st.set_page_config(page_title="BankInsight 360 - Zambia", page_icon="🏦", layout="wide")

D = ROOT / "dashboards"
pages = {
    "Overview": [
        st.Page(D / "executive_overview.py", title="Executive overview", icon="📊", default=True),
    ],
    "Banking": [
        st.Page(D / "banking_sector.py", title="Banking sector", icon="🏦"),
        st.Page(D / "credit_deposits.py", title="Credit & deposits", icon="💳"),
        st.Page(D / "bank_comparison.py", title="Bank comparison", icon="⚖️"),
    ],
    "Access & payments": [
        st.Page(D / "financial_inclusion.py", title="Financial inclusion", icon="👥"),
        st.Page(D / "digital_payments.py", title="Digital payments", icon="📱"),
    ],
    "Economy": [
        st.Page(D / "macroeconomic.py", title="Macroeconomic", icon="📈"),
        st.Page(D / "forecasting.py", title="Forecasting", icon="🔮"),
    ],
    "Data": [
        st.Page(D / "data_explorer.py", title="Data explorer", icon="🔎"),
        st.Page(D / "reports.py", title="Reports & exports", icon="📄"),
    ],
}
nav = st.navigation(pages)
with st.sidebar:
    st.markdown("### BankInsight 360\nZambia banking intelligence from public data")
    st.caption("Sources: Bank of Zambia (via IMF and BoZ website), ZamStats, World Bank, IMF, bank financial statements. "
               "Not an official publication of any of these institutions.")
nav.run()
