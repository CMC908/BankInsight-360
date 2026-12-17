# Dataset sources

All sources were accessed and checked on 17 December 2026. Exact series codes for every indicator are in
`config/indicators.yaml` (`selector`) and on each row of the data (`source_series`).

| Source | Publisher | Access | Frequency | Used for | Licence |
|---|---|---|---|---|---|
| Financial Soundness Indicators, FSIBSIS | IMF (data reported by the Bank of Zambia) | SDMX 2.1 API `https://api.imf.org/external/sdmx/2.1/data/IMF.STA,FSIBSIS/ZMB` | Quarterly, 2007- | Banking-sector balance sheet, income and capital; all soundness ratios | IMF terms of use, attribution |
| Monetary and Financial Statistics, ODC | IMF (BoZ data) | `.../IMF.STA,MFS_ODC/ZMB` | Monthly | Private-sector credit, claims on government, deposits | IMF terms of use |
| Monetary and Financial Statistics, Interest Rates | IMF (BoZ data) | `.../IMF.STA,MFS_IR/ZMB` | Monthly, ends 2021-06 | Deposit rate, T-bill yield (limited) | IMF terms of use |
| Exchange Rates (ER) | IMF | `.../IMF.STA,ER/ZMB` | Monthly | ZMW/USD and ZMW/EUR | IMF terms of use |
| Consumer Price Index (CPI) | IMF (ZamStats data) | `.../IMF.STA,CPI/ZMB` | Monthly | CPI, headline and food inflation | IMF terms of use |
| Financial Access Survey (FAS) | IMF (BoZ data) | `.../IMF.STA,FAS/ZMB` | Annual, 2004- | Access points, depositors/borrowers, deposits/loans, mobile money, digital banking | IMF terms of use |
| World Development Indicators / Global Findex | World Bank | `https://api.worldbank.org/v2/country/ZMB/indicator/{code}` | Annual; Findex survey years | GDP, inflation, NPL cross-check, account ownership by group | CC BY 4.0 |
| BoZ website data views | Bank of Zambia | `https://www.boz.zm/api/v1/views/{view}` (JSON behind the website; undocumented) | Per decision; daily | Policy rate, overnight lending facility rate, daily ZMW/USD fixings (2026) | Public information, attribution |
| Monthly inflation releases | Zambia Statistics Agency | WordPress REST API `https://www.zamstats.gov.zm/wp-json/wp/v2/posts?search=inflation` | Monthly | Headline, food and non-food inflation extracted from release text (cross-check of IMF CPI) | Public statistics, attribution |
| Bank financial statements FY2024 | Absa, AB Bank, Zanaco, Standard Chartered, Stanbic (and Access Bank when its site allows download) | PDFs from bank websites and the Lusaka Securities Exchange (`config/bank_reports.yaml`) | Annual / quarterly | Bank comparison | Mandatory public disclosures (BFSA 2017 s.92(1); LuSE listing rules) |

## Reliability notes
* **IMF datasets** are official statistics reported by the Bank of Zambia / ZamStats. They are revised; each update
  re-downloads them (with `--force`) and stores the vintage date in the file sidecar.
* **World Bank WDI** values for Zambian banking ratios are themselves compiled from the IMF FSI data; they are used as
  a cross-check, not as an independent source. The API is intermittently unavailable (HTTP 502/timeouts).
* **BoZ website views** are not a documented API. The loader fails loudly if their structure changes.
* **ZamStats release text** is parsed with strict patterns; months with conflicting statements are dropped and every
  statement is saved with its evidence sentence (`data/processed/../raw/zamstats/zamstats_extracted_statements.csv`).
* **Bank statements** differ in basis (regulatory vs IFRS, bank vs group, audited vs unaudited). Extracted values are
  checked against manual reading (`data/external/bank_report_verification.csv`).

## Citation
When publishing figures from BankInsight 360, cite the original publisher (e.g. "IMF Financial Soundness Indicators,
data reported by the Bank of Zambia, accessed 17 December 2026"), not BankInsight 360.
