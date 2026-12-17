# Start here

BankInsight 360 is a dashboard and data pipeline for Zambian banking and financial statistics, built only from
public sources (IMF, World Bank, Bank of Zambia, ZamStats, published bank statements).

## Fastest way to see it (5 minutes, no database, no internet)
The package already contains processed data.

**Windows**
```bat
setup_windows.bat
run_windows.bat
```

**Ubuntu / Linux / macOS**
```bash
./setup_linux.sh
./run_linux.sh
```
Open <http://localhost:8501>. Without a database, the footer of each page says it is reading `data/processed`.

## Full setup with PostgreSQL
1. Install PostgreSQL and create a database and user (docs/installation_windows.md or docs/installation_linux.md).
2. Edit `.env` (created by the setup script from `.env.example`): `PGHOST`, `PGUSER`, `PGPASSWORD`, `PGDATABASE`.
3. Load the bundled data into PostgreSQL:
   `python scripts/initialize_database.py` (use `.venv\Scripts\python.exe` on Windows, `.venv/bin/python` on Linux).
4. Refresh from the sources when online: `python scripts/update_data.py`.

## Where to look next
| You want to… | Read |
|---|---|
| Know which data exist and which do not | docs/data_availability_report.md |
| Understand formulas, units, forecasts | docs/methodology.md |
| Know what the figures cannot tell you | docs/limitations.md |
| Use the dashboard | docs/user_guide.md |
| See the code structure | docs/architecture.md |
| Check the installation | `python scripts/verify_installation.py` |
| Run the tests | `python -m pytest -q` |

Forecasts in this project are statistical estimates, not official projections. Nothing here is an official
publication of the Bank of Zambia or any other institution.
