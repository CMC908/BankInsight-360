# Data availability report

Generated automatically by `bankinsight.reporting.availability_report` from the update finished 2026-12-17T13:52:15Z UTC. Sources were probed and checked on 2026-12-17.

BankInsight 360 uses only data that could be retrieved from official or primary public sources. Nothing in the dashboards is estimated, interpolated or invented. Each requested indicator is classified as:

- **VERIFIED** - retrieved from an official source and passes validation.
- **LIMITED** - retrieved, but with a limitation stated in the Notes column and on the dashboard.
- **UNAVAILABLE** - not obtainable (or excluded as implausible). It is shown as missing, never filled.

**Summary:** 67 verified, 6 limited, 2 unavailable source indicators; 15 derived indicators computed from verified inputs; 9,754 usable observations.

## Source indicators

| Class | Indicator | ID | Source | Freq | Unit | Obs | Coverage | Notes |
|---|---|---|---|---|---|---|---|---|
| VERIFIED | Overnight Lending Facility rate | boz_olf_rate | Bank of Zambia website data views | E | PCT | 25 | 2020-11-18 - 2026-09-30 |  |
| VERIFIED | Monetary Policy Rate | boz_policy_rate | Bank of Zambia website data views | E | PCT | 24 | 2020-11-18 - 2026-09-30 |  |
| VERIFIED | Food inflation (year on year) | cpi_food_inflation_yoy | IMF Consumer Price Index | M | PCT | 166 | 2013-M01 - 2026-M10 |  |
| VERIFIED | Consumer price index, all items (2009 = 100) | cpi_index | IMF Consumer Price Index | M | INDEX | 202 | 2010-M01 - 2026-M10 |  |
| VERIFIED | Monthly inflation (CPI, month on month) | cpi_inflation_mom | IMF Consumer Price Index | M | PCT | 501 | 1985-M02 - 2026-M10 |  |
| VERIFIED | Annual inflation (CPI, year on year) | cpi_inflation_yoy | IMF Consumer Price Index | M | PCT | 490 | 1986-M01 - 2026-M10 |  |
| VERIFIED | Kwacha per euro (period average) | xr_zmw_eur_avg | IMF Exchange Rates | M | ZMW_PER_EUR | 334 | 1999-M01 - 2026-M10 |  |
| VERIFIED | Kwacha per US dollar (period average) | xr_zmw_usd_avg | IMF Exchange Rates | M | ZMW_PER_USD | 838 | 1957-M01 - 2026-M10 |  |
| VERIFIED | Kwacha per US dollar (end of period) | xr_zmw_usd_eop | IMF Exchange Rates | M | ZMW_PER_USD | 838 | 1957-M01 - 2026-M10 |  |
| VERIFIED | ATMs per 100,000 adults | fas_atms_per_100k | IMF Financial Access Survey | A | PER_100K_ADULTS | 22 | 2004 - 2025 |  |
| VERIFIED | Bank agent outlets | fas_bank_agents | IMF Financial Access Survey | A | COUNT | 12 | 2014 - 2025 |  |
| VERIFIED | Outstanding deposits with commercial banks | fas_bank_deposits | IMF Financial Access Survey | A | ZMW | 22 | 2004 - 2025 |  |
| VERIFIED | Outstanding deposits with commercial banks (% of GDP) | fas_bank_deposits_gdp | IMF Financial Access Survey | A | PCT_GDP | 22 | 2004 - 2025 |  |
| VERIFIED | Outstanding loans from commercial banks | fas_bank_loans | IMF Financial Access Survey | A | ZMW | 22 | 2004 - 2025 |  |
| VERIFIED | Outstanding loans from commercial banks (% of GDP) | fas_bank_loans_gdp | IMF Financial Access Survey | A | PCT_GDP | 22 | 2004 - 2025 |  |
| VERIFIED | Borrowers from commercial banks per 1,000 adults | fas_borrowers_per_1000 | IMF Financial Access Survey | A | PER_1000_ADULTS | 22 | 2004 - 2025 |  |
| VERIFIED | Commercial bank branches per 100,000 adults | fas_branches_per_100k | IMF Financial Access Survey | A | PER_100K_ADULTS | 22 | 2004 - 2025 |  |
| VERIFIED | Number of commercial banks | fas_commercial_banks | IMF Financial Access Survey | A | COUNT | 22 | 2004 - 2025 |  |
| VERIFIED | Depositors with commercial banks per 1,000 adults | fas_depositors_per_1000 | IMF Financial Access Survey | A | PER_1000_ADULTS | 22 | 2004 - 2025 |  |
| VERIFIED | Mobile and internet banking transactions (number) | fas_digital_banking_transactions | IMF Financial Access Survey | A | COUNT | 12 | 2014 - 2025 |  |
| VERIFIED | Mobile and internet banking transactions (value) | fas_digital_banking_value | IMF Financial Access Survey | A | ZMW | 12 | 2014 - 2025 |  |
| VERIFIED | Active mobile money accounts | fas_mm_accounts_active | IMF Financial Access Survey | A | COUNT | 17 | 2009 - 2025 |  |
| VERIFIED | Active mobile money accounts per 1,000 adults | fas_mm_accounts_active_per_1000 | IMF Financial Access Survey | A | PER_1000_ADULTS | 17 | 2009 - 2025 |  |
| VERIFIED | Registered mobile money accounts | fas_mm_accounts_registered | IMF Financial Access Survey | A | COUNT | 17 | 2009 - 2025 |  |
| VERIFIED | Active mobile money agent outlets | fas_mm_agents_active | IMF Financial Access Survey | A | COUNT | 17 | 2009 - 2025 |  |
| VERIFIED | Balances on active mobile money accounts | fas_mm_balances | IMF Financial Access Survey | A | ZMW | 15 | 2011 - 2025 |  |
| VERIFIED | Mobile money transactions (value) | fas_mm_transaction_value | IMF Financial Access Survey | A | ZMW | 15 | 2011 - 2025 |  |
| VERIFIED | Mobile money transactions (value, % of GDP) | fas_mm_transaction_value_gdp | IMF Financial Access Survey | A | PCT_GDP | 15 | 2011 - 2025 |  |
| VERIFIED | Mobile money transactions (number) | fas_mm_transactions | IMF Financial Access Survey | A | COUNT | 15 | 2011 - 2025 |  |
| VERIFIED | Average capital and reserves | fsi_average_capital | IMF Financial Soundness Indicators - balance sheet, income statement and memorandum series | Q | ZMW | 76 | 2007-Q1 - 2025-Q4 |  |
| VERIFIED | Average total assets | fsi_average_total_assets | IMF Financial Soundness Indicators - balance sheet, income statement and memorandum series | Q | ZMW | 76 | 2007-Q1 - 2025-Q4 |  |
| VERIFIED | Customer deposits of deposit takers | fsi_customer_deposits | IMF Financial Soundness Indicators - balance sheet, income statement and memorandum series | Q | ZMW | 76 | 2007-Q1 - 2025-Q4 |  |
| VERIFIED | Foreign-currency loans | fsi_fx_loans | IMF Financial Soundness Indicators - balance sheet, income statement and memorandum series | Q | ZMW | 76 | 2007-Q1 - 2025-Q4 |  |
| VERIFIED | Gross income (year to date) | fsi_gross_income | IMF Financial Soundness Indicators - balance sheet, income statement and memorandum series | Q | ZMW | 76 | 2007-Q1 - 2025-Q4 |  |
| VERIFIED | Gross loans of deposit takers | fsi_gross_loans | IMF Financial Soundness Indicators - balance sheet, income statement and memorandum series | Q | ZMW | 76 | 2007-Q1 - 2025-Q4 |  |
| VERIFIED | Liquid assets | fsi_liquid_assets | IMF Financial Soundness Indicators - balance sheet, income statement and memorandum series | Q | ZMW | 76 | 2007-Q1 - 2025-Q4 |  |
| VERIFIED | Annualized net income after taxes | fsi_net_income_annualized | IMF Financial Soundness Indicators - balance sheet, income statement and memorandum series | Q | ZMW | 76 | 2007-Q1 - 2025-Q4 |  |
| VERIFIED | Net interest income (year to date) | fsi_net_interest_income | IMF Financial Soundness Indicators - balance sheet, income statement and memorandum series | Q | ZMW | 76 | 2007-Q1 - 2025-Q4 |  |
| VERIFIED | Noninterest expenses (year to date) | fsi_noninterest_expenses | IMF Financial Soundness Indicators - balance sheet, income statement and memorandum series | Q | ZMW | 76 | 2007-Q1 - 2025-Q4 |  |
| VERIFIED | Nonperforming loans | fsi_npl | IMF Financial Soundness Indicators - balance sheet, income statement and memorandum series | Q | ZMW | 76 | 2007-Q1 - 2025-Q4 |  |
| VERIFIED | Total regulatory capital | fsi_regulatory_capital | IMF Financial Soundness Indicators - balance sheet, income statement and memorandum series | Q | ZMW | 76 | 2007-Q1 - 2025-Q4 |  |
| VERIFIED | Risk-weighted assets | fsi_rwa | IMF Financial Soundness Indicators - balance sheet, income statement and memorandum series | Q | ZMW | 76 | 2007-Q1 - 2025-Q4 |  |
| VERIFIED | Short-term liabilities | fsi_short_term_liabilities | IMF Financial Soundness Indicators - balance sheet, income statement and memorandum series | Q | ZMW | 76 | 2007-Q1 - 2025-Q4 |  |
| VERIFIED | Tier 1 capital | fsi_tier1_capital | IMF Financial Soundness Indicators - balance sheet, income statement and memorandum series | Q | ZMW | 76 | 2007-Q1 - 2025-Q4 |  |
| VERIFIED | Total assets of deposit takers | fsi_total_assets | IMF Financial Soundness Indicators - balance sheet, income statement and memorandum series | Q | ZMW | 76 | 2007-Q1 - 2025-Q4 |  |
| VERIFIED | Bank claims on central government | odc_government_claims | IMF Monetary and Financial Statistics - Other Depository Corporations | M | ZMW | 298 | 2001-M12 - 2026-M09 |  |
| VERIFIED | Other deposits in broad money | odc_other_deposits | IMF Monetary and Financial Statistics - Other Depository Corporations | M | ZMW | 298 | 2001-M12 - 2026-M09 |  |
| VERIFIED | Bank claims on the private sector | odc_private_credit | IMF Monetary and Financial Statistics - Other Depository Corporations | M | ZMW | 298 | 2001-M12 - 2026-M09 |  |
| VERIFIED | Total assets of other depository corporations | odc_total_assets | IMF Monetary and Financial Statistics - Other Depository Corporations | M | ZMW | 298 | 2001-M12 - 2026-M09 |  |
| VERIFIED | Transferable deposits in broad money | odc_transferable_deposits | IMF Monetary and Financial Statistics - Other Depository Corporations | M | ZMW | 298 | 2001-M12 - 2026-M09 |  |
| VERIFIED | Account ownership, age 15+ (Findex) | wb_account_ownership | World Bank World Development Indicators and Global Findex | A | PCT | 5 | 2011 - 2024 |  |
| VERIFIED | Account ownership, women 15+ (Findex) | wb_account_ownership_female | World Bank World Development Indicators and Global Findex | A | PCT | 5 | 2011 - 2024 |  |
| VERIFIED | Account ownership, men 15+ (Findex) | wb_account_ownership_male | World Bank World Development Indicators and Global Findex | A | PCT | 5 | 2011 - 2024 |  |
| VERIFIED | Account ownership, adults 25+ (Findex) | wb_account_ownership_older | World Bank World Development Indicators and Global Findex | A | PCT | 5 | 2011 - 2024 |  |
| VERIFIED | Account ownership, poorest 40% (Findex) | wb_account_ownership_poorest40 | World Bank World Development Indicators and Global Findex | A | PCT | 5 | 2011 - 2024 |  |
| VERIFIED | Account ownership, primary education or less (Findex) | wb_account_ownership_primary_edu | World Bank World Development Indicators and Global Findex | A | PCT | 5 | 2011 - 2024 |  |
| VERIFIED | Account ownership, richest 60% (Findex) | wb_account_ownership_richest60 | World Bank World Development Indicators and Global Findex | A | PCT | 5 | 2011 - 2024 |  |
| VERIFIED | Account ownership, secondary education or more (Findex) | wb_account_ownership_secondary_edu | World Bank World Development Indicators and Global Findex | A | PCT | 5 | 2011 - 2024 |  |
| VERIFIED | Account ownership, young adults 15-24 (Findex) | wb_account_ownership_young | World Bank World Development Indicators and Global Findex | A | PCT | 5 | 2011 - 2024 |  |
| VERIFIED | Broad money (% of GDP) | wb_broad_money_gdp | World Bank World Development Indicators and Global Findex | A | PCT_GDP | 60 | 1965 - 2025 |  |
| VERIFIED | Bank capital to assets ratio (WDI) | wb_capital_to_assets | World Bank World Development Indicators and Global Findex | A | PCT | 19 | 2007 - 2025 |  |
| VERIFIED | Real GDP growth | wb_gdp_growth | World Bank World Development Indicators and Global Findex | A | PCT | 65 | 1961 - 2025 |  |
| VERIFIED | GDP, current prices | wb_gdp_lcu | World Bank World Development Indicators and Global Findex | A | ZMW | 66 | 1960 - 2025 |  |
| VERIFIED | Inflation, consumer prices (annual average) | wb_inflation | World Bank World Development Indicators and Global Findex | A | PCT | 40 | 1986 - 2025 |  |
| VERIFIED | Bank nonperforming loans to gross loans (WDI) | wb_npl_ratio | World Bank World Development Indicators and Global Findex | A | PCT | 19 | 2007 - 2025 |  |
| VERIFIED | Population | wb_population | World Bank World Development Indicators and Global Findex | A | COUNT | 66 | 1960 - 2025 |  |
| VERIFIED | Domestic credit to private sector (% of GDP) | wb_private_credit_gdp | World Bank World Development Indicators and Global Findex | A | PCT_GDP | 15 | 2011 - 2025 |  |
| LIMITED | BoZ daily reference rate, ZMW per USD (mid) | boz_zmw_usd_daily | Bank of Zambia website data views | D | ZMW_PER_USD | 191 | 2026-01-22 - 2026-12-17 | The BoZ view returns only recent fixings (2026); of several fixings per day, the last one is used. |
| LIMITED | Deposit rate (IFS) | imf_deposit_rate | IMF Monetary and Financial Statistics - Interest Rates | M | PCT | 518 | 1978-M01 - 2021-M06 | Series ends June 2021; the IFS definition for Zambia is not documented in the API. |
| LIMITED | Treasury bill yield | imf_tbill_yield | IMF Monetary and Financial Statistics - Interest Rates | M | PCT | 509 | 1978-M01 - 2021-M06 | Series ends June 2021. |
| LIMITED | Annual food inflation, ZamStats release | zamstats_food_inflation | Zambia Statistics Agency monthly inflation releases | M | PCT | 26 | 2024-07 - 2026-11 | Parsed from release text; months published only as images are missing. |
| LIMITED | Annual inflation, ZamStats release | zamstats_inflation | Zambia Statistics Agency monthly inflation releases | M | PCT | 29 | 2024-07 - 2026-11 | Parsed from release text; months published only as images are missing. |
| LIMITED | Annual non-food inflation, ZamStats release | zamstats_nonfood_inflation | Zambia Statistics Agency monthly inflation releases | M | PCT | 24 | 2024-07 - 2026-07 | Parsed from release text; months published only as images are missing. |
| UNAVAILABLE | Lending rate (IFS) | imf_lending_rate | IMF Monetary and Financial Statistics - Interest Rates | M | PCT | 516 | 1978-M01 - 2021-M06 | Ends June 2021 and is implausible as a commercial bank lending rate: it is at or below the BoZ policy rate in 2021 (8.5% in June 2021 vs a 9.0% policy rate from February 2021). Kept for transparency, not charted. |
| UNAVAILABLE | Interest rate spread (lending minus deposit rate) | wb_interest_spread | World Bank World Development Indicators and Global Findex | A | PCT_POINTS | 43 | 1978 - 2020 | Built from the IFS lending rate flagged as implausible (imf_lending_rate); ends 2020. |

## Derived indicators

Computed by BankInsight 360 only for periods where every input is observed (see docs/methodology.md).

| ID | Indicator | Formula | Freq |
|---|---|---|---|
| npl_ratio | Nonperforming loans to gross loans | 100 * fsi_npl / fsi_gross_loans | Q |
| capital_adequacy_ratio | Regulatory capital to risk-weighted assets | 100 * fsi_regulatory_capital / fsi_rwa | Q |
| tier1_ratio | Tier 1 capital to risk-weighted assets | 100 * fsi_tier1_capital / fsi_rwa | Q |
| return_on_assets | Return on assets | 100 * fsi_net_income_annualized / fsi_average_total_assets | Q |
| return_on_equity | Return on equity | 100 * fsi_net_income_annualized / fsi_average_capital | Q |
| liquid_assets_to_total_assets | Liquid assets to total assets | 100 * fsi_liquid_assets / fsi_total_assets | Q |
| liquid_assets_to_st_liabilities | Liquid assets to short-term liabilities | 100 * fsi_liquid_assets / fsi_short_term_liabilities | Q |
| loans_to_deposits | Gross loans to customer deposits | 100 * fsi_gross_loans / fsi_customer_deposits | Q |
| fx_loans_share | Foreign-currency loans to gross loans | 100 * fsi_fx_loans / fsi_gross_loans | Q |
| cost_to_income | Noninterest expenses to gross income | 100 * fsi_noninterest_expenses / fsi_gross_income | Q |
| nii_share | Net interest income to gross income | 100 * fsi_net_interest_income / fsi_gross_income | Q |
| odc_deposits | Bank deposits in broad money (transferable + other) | odc_transferable_deposits + odc_other_deposits | M |
| private_credit_to_deposits | Private-sector credit to deposits in broad money | 100 * odc_private_credit / odc_deposits | M |
| policy_rate_month_end | Monetary Policy Rate at month end | last MPC decision on or before each month end (step function, not interpolation) | M |
| real_policy_rate | Real policy rate (policy rate minus annual inflation) | policy_rate_month_end - cpi_inflation_yoy | M |

## Cross-source checks

| Check | Compared | Within tolerance | Max difference | Tolerance | Passed | Outside tolerance | Note |
|---|---|---|---|---|---|---|---|
| Computed NPL ratio (Q4) vs World Bank NPL ratio | 19 | 19 | 0.0 | 0.15 percentage points | yes | - | years 2007-2025 |
| IMF CPI year-on-year vs ZamStats release | 28 | 28 | 0.0 | 0.15 percentage points | yes | - | IMF value rounded to 1 decimal like the release |
| FAS commercial-bank deposits vs FAS deposits % GDP x WB GDP | 22 | 21 | 7.6675 | 1.0 percent | no | 2025: 7.6675 | Confirms IMF XDC values are in kwacha units (not millions). A year outside tolerance usually means FAS used a different GDP estimate (vintage) than the current World Bank figure, typically for the latest year. |

## Bank statements

| Bank | Report | Basis | Status | Fields | Notes |
|---|---|---|---|---|---|
| absa | absa_2024 | boz_s92_regulatory | available | customer_deposits, net_loans, profit_after_tax, regulatory_capital, risk_weighted_assets, total_assets | - |
| access | access_2024 | boz_s92_regulatory | available | customer_deposits, liquidity_ratio_pct, net_loans, profit_after_tax, regulatory_capital, shareholders_equity, total_assets | access_2024.customer_deposits: 2 different lines match; using the first (page 1) |
| abz | abz_2024 | boz_s92_regulatory | available | customer_deposits, liquidity_ratio_pct, net_loans, profit_after_tax, regulatory_capital, risk_weighted_assets, shareholders_equity, total_assets | - |
| zanaco | zanaco_2024 | ifrs_audited_summary | available | customer_deposits, net_loans, profit_after_tax, shareholders_equity, total_assets | zanaco_2024.shareholders_equity: 2 different lines match; using the first (page 2) |
| scbz | scbz_2024 | ifrs_audited_summary | available | customer_deposits, net_loans, profit_after_tax, shareholders_equity, total_assets | - |
| stanbic | stanbic_2024 | ifrs_annual_report | available | profit_after_tax | - |
| fnb | - | - | unavailable | - | No FY2024 financial statement PDF was found on the bank's website or the LuSE site (FNB Zambia is not listed). |

Every extracted figure is compared with a manually checked value in `data/external/bank_report_verification.csv` (49 of 49 items matched in the last update). Statements use different bases (BoZ s.92 regulatory statements, abridged audited IFRS results, an IFRS annual report), so the dashboard compares ratios with warnings rather than ranking banks.

Report URLs:

- Absa Bank Zambia Plc: https://www.absa.co.zm/content/dam/zambia/absa/pdf/reports/2024-q4-financial-statement.pdf
- Access Bank Zambia Limited: https://zambia.accessbankplc.com/access/media/Media-PDF-Attachment/2024-Q4-Financial-Statement.pdf?ext=.pdf
- AB Bank Zambia Limited: https://www.abbank.co.zm/wp-content/uploads/2025/04/ABZ-Financials-4th-Quarter-2024.pdf
- Zambia National Commercial Bank Plc (Zanaco): https://luse.co.zm/wp-content/uploads/2025/03/ZANACO-FY-2024-ABRIDGED-FINANCIALS-SENS-06.03.2025.pdf
- Standard Chartered Bank Zambia Plc: https://luse.co.zm/wp-content/uploads/2025/03/SCB-ABRIDGED-RESULTS-SENS-Announcement-FY2024-07.03.2025.pdf
- Stanbic Bank Zambia Limited: https://www.stanbicbank.co.zm/static_file/Zambia/filedownloads/StanbicBankZambiaAnnualReport2024.pdf

## Requested data with no public machine-readable source

| Data | Finding |
|---|---|
| Provincial / district banking, credit or inclusion data | Not published in machine-readable form by BoZ or ZamStats; FinScope Zambia survey reports give some provincial figures only as PDF tables for survey years. Not used, not estimated. |
| Individual-bank NPL ratios, capital ratios and liquidity for all banks | Only in each bank's own s.92 statement PDF; collected for the banks listed under Bank statements below. |
| Monthly mobile-money / payment-system volumes by provider | BoZ publishes National Payment Systems statistics as periodic PDF/press material; annual totals are taken from the IMF FAS instead. |
| Interbank rate history | BoZ website view for the overnight interbank rate returned no rows on 2026-12-17. |
| BoZ inflation table | BoZ inflation view returned no rows; ZamStats releases and the IMF CPI dataset are used. |
| Lending-rate series after June 2021 | IMF MFS_IR ends in 2021-06; the series is also excluded as implausible (8.5% in 2021 vs a World Bank 2020 value of 9.5% and a policy rate around 8-9%). |
| ZamStats provincial inflation | Published inside release text and images without a consistent machine-readable month/value structure; not parsed. |

## What this means for users

- Headline banking-sector figures are national aggregates for all deposit takers; they cannot be split by bank, province or product from public data.
- The latest period differs by indicator (monthly series end around two months before today, quarterly FSI data about one quarter later, annual FAS/WDI data up to a year later). Every chart and KPI states its period.
- World Bank API requests sometimes fail (HTTP 502 / timeouts). Failed indicators are listed as UNAVAILABLE for that update; running `python scripts/update_data.py` again retries them.
