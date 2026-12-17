# Limitations

BankInsight 360 shows what public data allow, and says where they stop. Read this before using the figures for
decisions.

## Data coverage
1. **No bank-by-bank supervisory data.** Sector figures (NPLs, capital, liquidity, earnings) are national aggregates
   for all deposit takers from the IMF FSI database. Individual banks appear only through their own published
   statements, for the banks whose statements could be downloaded and parsed (FY2024: Absa, AB Bank, Zanaco,
   Standard Chartered, Stanbic - profit only - and Access Bank when its website permits the download). FNB Zambia's
   FY2024 statement was not found.
2. **No provincial or district data.** Neither BoZ nor ZamStats publishes machine-readable sub-national banking or
   inclusion data. None are shown, and none are estimated.
3. **Publication lags differ.** Monthly series (credit, deposits, CPI, exchange rates) end roughly two months before
   today; quarterly FSI data about a quarter later; annual FAS and World Bank data up to a year later; Findex only
   in survey years (2011, 2014, 2017, 2021, 2024).
4. **Interest rates.** The IMF lending rate series is excluded as implausible and the MFS interest-rate dataset ends
   in June 2021. Policy-rate history on the BoZ website starts in November 2020; earlier decisions are not shown.
5. **One inconsistent BoZ policy-rate record.** The BoZ website lists two records for the February 2021 meeting
   (16 Feb: 9.00%, 17 Feb: 8.50%). The 9.00% record says the next update is May 2022, which does not fit a February
   2021 meeting; it is probably the February 2022 decision filed under the wrong date. It is flagged
   `excluded:source_inconsistent` and not corrected; the February 2022 decision is therefore missing from the
   history (the rate in force stays at the November 2021 level of 9.00%, so month-end values are unaffected).
6. **Daily exchange rates** from the BoZ website cover 2026 only (the view returns recent fixings); the last fixing
   of each day is used. The long history comes from IMF monthly averages.
7. **World Bank API reliability.** Some requests fail with HTTP 502 or time out. Failed indicators are reported as
   unavailable for that update and retried next time.

## Comparability
8. **Bank statements use different bases** - BoZ s.92 regulatory statements (unaudited, bank only), abridged audited
   IFRS results (bank or group), and an IFRS annual report (group). Example: Zanaco's regulatory year-to-date net
   income for 2024 is K1,730,382 thousand while its audited group profit is K1,793,357 thousand. Ratios are shown with
   warnings, not as rankings; sample shares are not market shares.
9. **ROA in the bank comparison** uses year-end assets (average assets are not published by all banks), unlike the
   sector ROA, which uses average assets.
10. **Nominal values.** Kwacha amounts are not adjusted for inflation; growth rates include price and exchange-rate
   effects.
11. **Series revisions.** IMF and World Bank data are revised. Figures can change between updates; the download date is
    stored with every raw file.

## Methods
12. **ZamStats figures** are extracted from release text with strict patterns. Only months with one consistent value
    are used; they match the IMF CPI to 0.1 pp for every overlapping month.
13. **PDF extraction** depends on each document's layout. Rules are verified against manual readings; a changed
    layout produces a reported failure, not a wrong number, unless the new layout happens to match a rule - which is
    why the manual verification file exists.
14. **Correlations** describe co-movement over the chosen window only and do not establish causation.

## Forecasts
15. Forecasts are **statistical estimates** from univariate models (no policy, fiscal or commodity-price
    information). They are not Bank of Zambia, ZamStats or IMF projections.
16. Six backtest folds are few; differences between models of a few percent may be chance, and 80% intervals based on
    six errors per horizon are rough and likely too narrow. Structural breaks (e.g. the 2020-21 debt crisis,
    exchange-rate shocks) are not anticipated by these models.

## Software
17. The Docker files were written but **not run** (Docker was not installed on the build machine). The GitHub
    Actions workflow runs on github.com/CMC908/BankInsight-360; see the Actions tab for its results. Windows scripts were written for Windows 10/11 but
    tested only for syntax on macOS.
18. The BoZ website "API" is undocumented and may change without notice.
