#!/usr/bin/env bash
# Start the BankInsight 360 dashboard on http://localhost:8501
set -euo pipefail
cd "$(dirname "$0")"
exec .venv/bin/python -m streamlit run app.py --server.port "${PORT:-8501}" --browser.gatherUsageStats false
