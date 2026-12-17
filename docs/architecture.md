# Architecture

```
            ┌───────────── sources ─────────────┐
            │ IMF SDMX API  World Bank API  BoZ │
            │ website views  ZamStats WP-JSON   │
            │ bank statement PDFs               │
            └────────────────┬──────────────────┘
                             │ ingestion/ (cached download, provenance sidecars → data/raw/)
                             ▼
     processing/ cleaning → standardization → validation  ──►  analytics/financial_ratios (derived)
                             │
                             ▼
      data/processed/ (Parquet, CSV, availability, cross-checks, provenance)
                             │ database/ (migrations, COPY + upsert)
                             ▼
                PostgreSQL schema "bankinsight" ──── views
                             │
         ┌───────────────────┼─────────────────────┐
         ▼                   ▼                     ▼
  Streamlit dashboards   reporting/ (PDF,     analytics/forecasting
  (app.py, dashboards/)  Excel, CSV)          (backtests, estimates)
```

## Packages (`src/bankinsight`)
| Package | Responsibility |
|---|---|
| `utils` | configuration (YAML + environment), logging, downloads with retries and provenance |
| `ingestion` | one loader per source; returns observations, an availability record per indicator and file records |
| `processing` | period parsing, units, validation, date-matched transformations |
| `database` | engine from environment, numbered SQL migrations, loading and queries |
| `analytics` | financial ratios, KPIs, trends/correlation, bank comparison, forecasting |
| `visualization` | number formatting, Plotly chart builders, dashboard data access |
| `reporting` | report content, PDF (reportlab), Excel (openpyxl), CSV, availability report |
| `pipeline.py` | end-to-end update; writes `last_update.json` and appends to `outputs/logs/update_history.jsonl` |

## Database
Tables: `units`, `data_sources`, `indicators`, `reporting_periods`, `financial_institutions`, `observations`,
`bank_financials`, `data_updates`, `schema_migrations`. Views: `observation_details`, `exchange_rates`,
`inflation_statistics`, `credit_statistics`, `deposit_statistics`, `financial_inclusion_indicators`, `latest_values`.

Integrity rules enforced by PostgreSQL:
* `observations (indicator_id, unit_code) → indicators (indicator_id, unit_code)`: an observation must use its
  indicator's unit.
* `observations (indicator_id, frequency) → indicators` and `(period_id, frequency) → reporting_periods`: a monthly
  indicator cannot be stored against a quarter.
* `UNIQUE (indicator_id, period_id)`: one value per indicator and period (updates are upserts).
* Values must be finite; `quality_flag` is `ok` or `excluded:<reason>`.

Subject tables requested in the specification (exchange rates, inflation, credit, deposits, inclusion) are views
over `observations`, so each figure is stored once with a single unit and provenance.

## Configuration
* `config/settings.yaml` - paths, HTTP behaviour, units, validation ranges, cross-checks, forecasting.
* `config/indicators.yaml` - indicator catalogue (unit, frequency, source selector, status, limitations, formulas).
* `config/sources.yaml` - source metadata, licences, methodology.
* `config/bank_reports.yaml` - bank statement URLs and extraction rules.
* `.env` - database connection only (never committed or packaged).

## Performance design
COPY into a temporary table plus one `INSERT … ON CONFLICT` merge; indexes on `(indicator_id, period_id)`,
period dates and bank/period; Streamlit caching (`st.cache_data`, 10 minutes). Measured timings are in
`outputs/benchmarks/benchmarks.md`.
