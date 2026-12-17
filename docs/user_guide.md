# User guide

Start the dashboard (`run_windows.bat` or `./run_linux.sh`) and open <http://localhost:8501>.

## Reading the numbers
* Every KPI shows **its own period** under the value: indicators are published with different lags.
* Changes are year-on-year: **%** for amounts, **pp** (percentage points) for rates.
* Kwacha amounts are nominal and shown as `K 12.35 bn` (billion) or `K 850.00 mn` (million).
* *limited* next to a value means the source has a documented limitation (see *Sources and notes* at the bottom of
  each page).

## Pages
| Page | What it shows | Watch out for |
|---|---|---|
| Executive overview | 12 headline indicators, NPL vs capital, inflation vs policy rate, data-quality checks | Different periods per KPI |
| Banking sector | Sector assets, loans, deposits; YoY/QoQ tables; soundness ratios with formulas | Nominal growth includes inflation and FX effects |
| Credit & deposits | Monthly private credit, government claims, deposits, credit/deposit ratio, growth vs inflation | Monthly data end ~2 months before today |
| Bank comparison | FY2024 figures of banks with downloadable statements, normalised ratios, growth, evidence lines | Different statement bases; not a ranking; not market shares |
| Financial inclusion | Findex account ownership by sex/income/age/education; FAS access points | Survey years only; no provincial data exist publicly |
| Digital payments | Mobile money and digital banking (annual FAS) | Annual only |
| Macroeconomic | Inflation, exchange rate with rolling averages, policy and market rates, GDP growth, correlation heatmap | Correlation is not causation |
| Forecasting | Backtested forecasts with intervals for 6 series | Estimates only - not official projections |
| Data explorer | Every observation, flags and notes; catalogue; availability; validation issues; CSV download | Excluded rows are kept for transparency |
| Reports & exports | Monthly, quarterly, annual, bank comparison and forecast evaluation reports (PDF, Excel, CSV) | Generated from the current processed data |

## Updating data
```bash
python scripts/update_data.py          # cached downloads, then processing, database, forecasts, reports
python scripts/update_data.py --force  # re-download everything (to pick up revisions)
```
Each run appends a summary to `outputs/logs/update_history.jsonl` and records a row in the `data_updates` table.
`update_data.py` also rewrites `docs/data_availability_report.md` from what was actually retrieved.

## Adding an indicator
1. Find the series code (IMF SDMX dimensions or World Bank code).
2. Add an entry in `config/indicators.yaml` with unit, frequency, source, selector, status and description.
3. Run `scripts/update_data.py`. If the selector matches several series, the loader stops with an error naming
   them - add the missing dimension to the selector.

## Adding a bank statement
Add an entry to `config/bank_reports.yaml` (URL, basis, entity, unit, periods and one regex rule per field), run
the update, compare the extracted values and evidence lines with the PDF, and record your manual check in
`data/external/bank_report_verification.csv`.
