"""Generate and download reports (PDF, Excel, CSV)."""

import streamlit as st

from bankinsight.reporting.generate import generate
from bankinsight.reporting.report_data import REPORT_TYPES
from bankinsight.utils.configuration import path

st.title("Reports and exports")
st.caption("Reports are built from the processed data. Each one states its sources and that it is not an official "
           "publication of the Bank of Zambia or any other institution.")
names = {"monthly": "Monthly banking & macro brief", "quarterly": "Quarterly banking sector report",
         "annual": "Annual financial sector overview", "bank_comparison": "Bank comparison",
         "forecast_evaluation": "Forecast evaluation"}
kind = st.selectbox("Report", REPORT_TYPES, format_func=names.get)
formats = st.multiselect("Formats", ["pdf", "xlsx", "csv"], ["pdf", "xlsx"])
if st.button("Generate", type="primary"):
    try:
        files = generate(kind, tuple(formats))
        st.session_state["files"] = [str(f) for f in files]
        st.success(f"Created {len(files)} file(s) in outputs/reports")
    except FileNotFoundError as exc:
        st.error(str(exc))
mime = {".pdf": "application/pdf", ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ".csv": "text/csv"}
from pathlib import Path  # noqa: E402

for f in st.session_state.get("files", []):
    p = Path(f)
    st.download_button(f"Download {p.name}", p.read_bytes(), p.name, mime.get(p.suffix, "application/octet-stream"),
                       key=f)
st.divider()
existing = sorted(path("reports").glob("*.*"))
if existing:
    st.caption("Previously generated: " + ", ".join(p.name for p in existing))
