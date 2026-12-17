# BankInsight 360 — Zambia Banking Intelligence and Financial Analytics Platform

BankInsight 360 collects public data on Zambia's banking sector, financial inclusion, digital payments and
macroeconomy, checks it, stores it in PostgreSQL and presents it in a Streamlit dashboard with reports and
backtested forecasts.

**Data rule:** every figure comes from a named public source and can be traced to a downloaded file. Nothing is
invented, interpolated or estimated to fill gaps. Where data do not exist publicly, the dashboard says so. See
[docs/data_availability_report.md](docs/data_availability_report.md).

> Quick start: [START_HERE.md](START_HERE.md)

## What it covers
| Area | Content | Main source |
|---|---|---|
| Banking sector | Assets, loans, deposits, NPLs, capital, liquidity, earnings (quarterly, 2007-) and 11 IMF FSI ratios | IMF FSI (reported by the Bank of Zambia) |
| Credit & deposits | Private-sector credit, claims on government, deposits (monthly) | IMF Monetary & Financial Statistics |
| Bank comparison | FY2024 statements of Absa, AB Bank, Zanaco, Standard Chartered, Stanbic (and Access Bank when downloadable) | Bank websites, LuSE |
| Financial inclusion | Account ownership by sex, income, age, education; branches, ATMs, agents, depositors | World Bank Global Findex, IMF FAS |
| Digital payments | Mobile money accounts, transactions, values, agents; digital banking | IMF FAS |
| Macroeconomy | Inflation, exchange rates, policy and market rates, GDP growth | IMF CPI/ER/MFS, Bank of Zambia, ZamStats, World Bank |
| Forecasting | 6 series, 8 models, rolling-origin backtests vs a naive baseline, 80% intervals | Computed (labelled estimates) |

## Quality controls
* One unit and frequency per indicator, enforced in Python and by PostgreSQL foreign keys.
* Duplicate, conflict, range and gap checks; flagged rows are kept but excluded from analysis.
* Cross-source checks run on every update: computed NPL ratio vs World Bank, IMF CPI vs ZamStats releases, and an
  IMF unit check (deposits vs % of GDP × GDP).
* Bank PDF figures are stored with the source line they came from and compared with manual readings.
* Growth rates match periods by date, never by row position.

## Project layout
```
app.py                 Streamlit entry point (10 pages in dashboards/)
config/                settings, indicator catalogue, sources, bank statement rules
src/bankinsight/       ingestion, processing, database, analytics, visualization, reporting, pipeline
sql/                   schema.sql, indexes.sql, example_queries.sql, migrations/
scripts/               update_data, download_data, initialize_database, verify_installation,
                       run_benchmarks, build_notebooks, package_project
tests/                 unit, database and dashboard tests (synthetic fixtures only)
notebooks/             01 data exploration, 02 financial analysis, 03 forecasting
docs/                  availability report, sources, architecture, methodology, installation, user guide, limitations
data/                  raw downloads with provenance, processed data, manual verification file
outputs/               reports, forecasts, benchmarks, logs
```

## Common commands
```bash
python scripts/update_data.py            # download (cached) -> process -> PostgreSQL -> forecasts -> reports
python scripts/initialize_database.py    # create schema, load data/processed into PostgreSQL
streamlit run app.py                     # dashboard on http://localhost:8501
python -m pytest -q                      # tests
python scripts/run_benchmarks.py         # measured performance -> outputs/benchmarks/
python scripts/package_project.py        # build and test the distribution ZIP
```

## Measured performance
Timings on the build machine (Apple silicon, macOS, Python 3.12, PostgreSQL 18; 10,314 observations), median of
repeated runs, from `scripts/run_benchmarks.py` (full table: `outputs/benchmarks/benchmarks.md`):

| Operation | Time |
|---|---:|
| Validate all observations | 0.04 s |
| Compute 15 derived indicators | 0.04 s |
| Full database load incl. migrations (COPY + upsert) | 0.28 s |
| Upsert 10,314 rows: COPY vs row-by-row | 0.18 s vs 0.53 s |
| Dashboard queries (latest values / one series / YoY self-join) | 7 ms / 0.7 ms / 1 ms |
| CPI forecast backtest (8 models × 6 folds × 12 months) | 1.2 s |
| Quarterly report (PDF + Excel + CSV) | 0.02 s |

A full update from cached files takes about 10 s (mostly parsing six bank-statement PDFs). A first download takes
5-15 minutes, almost all of it waiting for the World Bank API.

## Requirements
Python 3.11+, PostgreSQL 14+ (optional: the dashboard falls back to `data/processed`), Windows 10/11 or
Ubuntu 22.04+. Database credentials are read only from environment variables or a local `.env` file.

## Licence
Code: MIT ([LICENSE](LICENSE)). Data: the terms of each publisher apply ([docs/dataset_sources.md](docs/dataset_sources.md)).
BankInsight 360 is not affiliated with, and its output is not an official publication of, the Bank of Zambia, the
Zambia Statistics Agency, the IMF, the World Bank or any bank.
