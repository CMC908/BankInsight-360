# Methodology

## 1. Principles
1. **Only real, sourced data.** Every observation comes from a downloaded file kept in `data/raw/` with its URL,
   download time and SHA-256 (`<file>.meta.json`, summarised in `data/processed/provenance.json`).
2. **No silent changes.** Missing values stay missing; gaps are listed (validation issue `gaps`), never interpolated.
   Implausible values are flagged `excluded:<reason>` and kept visible in the Data Explorer.
3. **One unit per indicator.** The catalogue (`config/indicators.yaml`) fixes each indicator's unit and frequency;
   the database enforces both with composite foreign keys, and Python code checks units before any arithmetic.
4. **Derived numbers are labelled.** Ratios computed by BankInsight 360 carry `source_id = derived` and their formula.
5. **Forecasts are estimates.** They are labelled as such everywhere and are never presented as Bank of Zambia,
   ZamStats or IMF projections.

## 2. Processing steps
| Step | Module | What happens |
|---|---|---|
| Download | `ingestion/*` | Cached downloads with retries; JSON/XML/PDF content checked before saving |
| Parse | `ingestion/*` | Source-specific parsers produce `indicator_id, period, frequency, value, unit, source_id, source_series, note` |
| Clean | `processing/cleaning.py` | Standard period labels (`2024`, `2024Q3`, `2024-09`, `2024-09-30`) and start/end dates; numeric parsing |
| Standardise | `processing/standardization.py` | Unit checks; kwacha scale conversion only between currency units; 2013 rebasing check for exchange rates |
| Validate | `processing/validation.py` | Catalogue, unit, duplicate/conflict, range and gap checks; cross-source checks |
| Derive | `analytics/financial_ratios.py` | Ratios on matching periods only |
| Store | `database/*` | PostgreSQL via migrations, COPY + upsert; also Parquet/CSV in `data/processed` |

## 3. Unit handling
* IMF series with `TYPE_OF_TRANSFORMATION = XDC` are delivered in **kwacha units** even though they carry `SCALE = 6`.
  This was confirmed by a cross-check repeated on every update: FAS commercial-bank deposits divided by
  (FAS deposits as % of GDP × World Bank GDP in current kwacha) agree to within 0.001% for 2004-2024.
* Bank statements are in **kwacha thousands** (`ZMW_TH`) as published; conversion to kwacha happens only for display.
* The kwacha was rebased on 1 January 2013 (1,000 old = 1 new). The IMF exchange-rate history is already expressed in
  rebased kwacha; the rebasing check found no old-kwacha values (0 rows converted). If a future download contained old
  kwacha values, they would be divided by 1,000 and noted on each row.

## 4. Growth rates
* Year-on-year: value in period *t* vs the period exactly one year earlier, matched by date
  (`100 × (x_t / x_{t-1y} − 1)`). Quarter-on-quarter and month-on-month likewise.
* If the comparison period is missing, the growth rate is missing. Rows are never shifted to fill a gap.
* For rates (%), changes are in percentage points (`x_t − x_{t-1y}`).
* Kwacha amounts are nominal. Growth includes inflation and, for foreign-currency balances, exchange-rate effects.

## 5. Derived indicators (IMF FSI Compilation Guide, 2019)
| Indicator | Formula | Inputs (IMF FSIBSIS codes) |
|---|---|---|
| NPL ratio | 100 × NPL / gross loans | NPF4_XDC / GF4_A_XDC |
| Capital adequacy ratio | 100 × regulatory capital / RWA | TREGK_XDC / RWA_XDC |
| Tier 1 ratio | 100 × Tier 1 capital / RWA | T1KXCSD_XDC / RWA_XDC |
| Return on assets | 100 × annualised net income after tax / average total assets | ANIAT_XDC / ATA_XDC |
| Return on equity | 100 × annualised net income after tax / average capital | ANIAT_XDC / ACR_XDC |
| Liquid assets / total assets | 100 × liquid assets / total assets | LIQA_XDC / TA_A_XDC |
| Liquid assets / short-term liabilities | 100 × liquid assets / ST liabilities | LIQA_XDC / STL_XDC |
| Loans / deposits | 100 × gross loans / customer deposits | GF4_A_XDC / F2MC_L_XDC |
| FX loans share | 100 × FX loans / gross loans | FCF4_XDC / GF4_A_XDC |
| Cost / income | 100 × non-interest expenses / gross income | NNINTEXP_XDC / GINC_XDC |
| Net interest income share | 100 × net interest income / gross income | NINTINC_XDC / GINC_XDC |
| ODC deposits | transferable + other deposits | IMF MFS_ODC |
| Private credit / deposits | 100 × claims on private sector / ODC deposits | IMF MFS_ODC |
| Policy rate at month end | last MPC decision on or before each month end (step function) | BoZ |
| Real policy rate | policy rate at month end − CPI inflation (yoy) | BoZ, IMF CPI |

The computed NPL ratio (Q4 of each year) is cross-checked against the World Bank series FB.AST.NPER.ZS, which is
compiled from the same IMF FSI data: they agree exactly for all overlapping years.

## 6. Correlation analysis
Pearson correlations use pairwise-complete observations, require at least 12 overlapping periods and are offered on
levels and on year-on-year changes (recommended, as trending levels correlate spuriously). **Correlation is not
causation**: the dashboard states this next to every correlation output. Linear trends (scikit-learn least squares)
are descriptive only.

## 7. Forecasting
* Eligible series: at least 48 consecutive monthly, 24 quarterly or 15 annual observations (`settings.yaml`).
  Only the latest gap-free segment is used.
* Models: naive (last value, **the baseline**), seasonal naive, moving average, simple exponential smoothing, damped
  Holt, ARIMA(1,1,0), ARIMA(0,1,1), SARIMA(0,1,1)(0,1,1)s. Amount series are modelled in logs.
* Evaluation: rolling-origin backtest with 6 folds; each fold trains only on data before its origin and forecasts the
  full horizon (12 months / 4 quarters). Metrics on the original scale: MAE, RMSE, sMAPE.
* Selection: the lowest-RMSE model is used only if it beats the naive baseline; otherwise the naive forecast is shown
  with a note. A note is also added when the gain is under 10% (likely chance with 6 folds).
* Intervals: point ± the 80% quantile of absolute backtest errors at each horizon step (relative errors for log
  series). With 6 folds these intervals are rough and probably too narrow; they reflect model error only, not
  structural breaks or policy changes.

## 8. Bank statement extraction
PDF text is extracted with pdfplumber (layout mode). Each figure is located by a rule in `config/bank_reports.yaml`
(a regular expression for the line label plus the column for each period), and the full source line is stored as
evidence. Figures are then compared with manually checked values in `data/external/bank_report_verification.csv`;
any mismatch is shown on the Bank comparison page. A rule that matches no line, or several different lines, is
reported, not guessed.
