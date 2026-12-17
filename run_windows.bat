@echo off
REM Start the BankInsight 360 dashboard on http://localhost:8501
cd /d "%~dp0"
.venv\Scripts\python.exe -m streamlit run app.py --server.port 8501 --browser.gatherUsageStats false
