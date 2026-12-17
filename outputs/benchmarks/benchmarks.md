# BankInsight 360 - measured performance

Generated 2026-12-17T13:52:33Z UTC on macOS-26.6-arm64-arm-64bit (Python 3.12.16). Dataset: 10,314 observations, 90 indicators.

| Operation | Median (s) | Min (s) | Runs |
|---|---:|---:|---:|
| read_parquet | 0.0008 | 0.0007 | 5 |
| validate_all | 0.0442 | 0.0439 | 5 |
| derived_indicators | 0.0362 | 0.036 | 5 |
| forecast_backtest_cpi_monthly | 1.1914 | 0.9257 | 2 |
| forecast_backtest_npl_quarterly | 0.1115 | 0.1113 | 3 |
| report_quarterly_pdf_xlsx_csv | 0.0183 | 0.017 | 3 |
| db_full_load_copy_with_migrations | 0.2784 | 0.2507 | 3 |
| db_upsert_copy (10,314 rows) | 0.1769 | 0.1737 | 3 |
| db_upsert_rowwise_executemany (10,314 rows) | 0.5255 | 0.5255 | 1 |
| db_query_latest_values_view | 0.0071 | 0.0066 | 10 |
| db_query_one_indicator_history | 0.0007 | 0.0006 | 10 |
| db_query_credit_yoy_self_join | 0.001 | 0.001 | 10 |
