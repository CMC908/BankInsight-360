@echo off
REM BankInsight 360 - setup on Windows 10/11. Requires Python 3.11+ from python.org (tick "Add python.exe to PATH").
cd /d "%~dp0"
set "PY=python"
where py >nul 2>nul && set "PY=py -3"
%PY% -c "import sys; assert sys.version_info >= (3, 11)" || (echo Python 3.11 or newer is required & exit /b 1)
%PY% -m venv .venv || exit /b 1
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt || exit /b 1
if not exist .env (
  copy .env.example .env >nul
  echo Created .env from .env.example - edit it with your PostgreSQL settings.
)
.venv\Scripts\python.exe scripts\verify_installation.py
echo.
echo Next: edit .env, then run:  .venv\Scripts\python.exe scripts\update_data.py   and   run_windows.bat
