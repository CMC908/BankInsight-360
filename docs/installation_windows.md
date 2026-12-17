# Installation on Windows 10/11

## 1. Prerequisites
1. **Python 3.11 or newer** from <https://www.python.org/downloads/windows/>. In the installer tick
   *Add python.exe to PATH*.
2. **PostgreSQL 14 or newer** (optional but recommended) from <https://www.postgresql.org/download/windows/>.
   Remember the password you set for the `postgres` user. Without PostgreSQL the dashboard runs from the files in
   `data/processed`.

## 2. Create the database (PostgreSQL)
Open *SQL Shell (psql)* from the Start menu, log in as `postgres`, and run (choose your own password):
```sql
CREATE USER bankinsight WITH PASSWORD 'choose-a-password';
CREATE DATABASE bankinsight OWNER bankinsight;
CREATE DATABASE bankinsight_test OWNER bankinsight;  -- optional, for the test suite
```

## 3. Install BankInsight 360
1. Extract `BankInsight_360_Zambia_Complete.zip`, e.g. to `C:\BankInsight360`.
2. Double-click `setup_windows.bat` (or run it in *Command Prompt*). It creates `.venv`, installs the packages and
   copies `.env.example` to `.env`.
3. Open `.env` in Notepad and set `PGPASSWORD` (and `PGUSER`, `PGDATABASE` if different). The password is stored only
   in this local file.

## 4. Load data and start
In Command Prompt inside the project folder:
```bat
.venv\Scripts\python.exe scripts\initialize_database.py
.venv\Scripts\python.exe scripts\update_data.py
run_windows.bat
```
The ZIP already contains processed data, so `initialize_database.py` alone is enough to fill PostgreSQL offline.
`update_data.py` downloads the latest data (needs internet; 5-15 minutes, mostly the World Bank API).
The dashboard opens at <http://localhost:8501>.

## 5. Check
```bat
.venv\Scripts\python.exe scripts\verify_installation.py
.venv\Scripts\python.exe -m pytest -q
```

## Troubleshooting
| Problem | Fix |
|---|---|
| `'python' is not recognized` | Re-run the Python installer and tick *Add to PATH*, or use `py -3` |
| `password authentication failed` | Check `PGUSER`/`PGPASSWORD` in `.env` |
| Port 8501 in use | `.venv\Scripts\python.exe -m streamlit run app.py --server.port 8502` |
| World Bank indicators listed as unavailable | Temporary API failure; run `scripts\update_data.py` again |
| Corporate proxy blocks downloads | Set `HTTPS_PROXY` in the Command Prompt before running `update_data.py` |
