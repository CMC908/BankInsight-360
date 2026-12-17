"""Create (and with --execute, run) the analysis notebooks in notebooks/ from the processed data."""

import argparse
from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
SETUP = """import sys
from pathlib import Path
ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT / "src"))
import pandas as pd
from bankinsight.utils.configuration import all_indicators, path
from bankinsight.processing.transformations import series
obs = pd.read_parquet(path("processed") / "observations.parquet")
cat = all_indicators()
print(f"{len(obs):,} observations, {obs['indicator_id'].nunique()} indicators")"""

NOTEBOOKS = {
    "01_data_exploration.ipynb": [
        ("md", "# 01 - Data exploration\nWhat was retrieved, from where, how far back, and what was excluded. All data are "
               "real public data loaded by `scripts/update_data.py`."),
        ("code", SETUP),
        ("md", "## Coverage by source"),
        ("code", "ok = obs[obs.quality_flag == 'ok']\nok.groupby('source_id').agg(indicators=('indicator_id', 'nunique'), "
                 "observations=('value', 'size'), first=('period_end', 'min'), last=('period_end', 'max'))"),
        ("md", "## Excluded rows (kept, never deleted)"),
        ("code", "obs[obs.quality_flag != 'ok'].groupby(['indicator_id', 'quality_flag']).size()"),
        ("md", "## Validation issues and cross-source checks"),
        ("code", "import json\nprint(pd.read_csv(path('processed') / 'validation_issues.csv').to_string(max_colwidth=90))\n"
                 "for c in json.load(open(path('processed') / 'cross_checks.json'))['checks']:\n"
                 "    print(c['check'], '| compared', c['compared'], '| passed', c['passed'], '| outside', c.get('outside_tolerance'))"),
        ("md", "## Latest value per indicator"),
        ("code", "from bankinsight.analytics.banking_indicators import coverage\ncoverage(obs).sort_values('last_period_end', "
                 "ascending=False)[['indicator_id', 'name', 'frequency', 'observations', 'first_period', 'last_period', 'status']]"),
    ],
    "02_financial_analysis.ipynb": [
        ("md", "# 02 - Banking-sector analysis\nSoundness ratios computed with IMF FSI Guide formulas from BoZ-reported "
               "IMF FSI data; credit growth vs inflation; bank comparison with caveats."),
        ("code", SETUP),
        ("md", "## Soundness ratios, last 8 quarters"),
        ("code", "ids = ['npl_ratio', 'capital_adequacy_ratio', 'tier1_ratio', 'return_on_assets', 'return_on_equity', "
                 "'liquid_assets_to_total_assets', 'loans_to_deposits', 'fx_loans_share', 'cost_to_income']\n"
                 "t = pd.DataFrame({i: series(obs, i) for i in ids}).tail(8).round(2)\nt.index = t.index.to_period('Q')\nt"),
        ("md", "## Cross-check: computed NPL ratio vs World Bank (Q4 values)"),
        ("code", "from bankinsight.processing.transformations import to_annual\nq4 = to_annual(series(obs, 'npl_ratio'), 'Q', 'last')\n"
                 "pd.DataFrame({'computed_Q4': q4.round(2), 'world_bank': series(obs, 'wb_npl_ratio').round(2)}).dropna().tail(10)"),
        ("md", "## Private-sector credit growth vs inflation (year on year, %)"),
        ("code", "from bankinsight.processing.transformations import growth\nd = pd.DataFrame({'credit_yoy': growth(series(obs, "
                 "'odc_private_credit'), 'M', 'yoy'), 'deposits_yoy': growth(series(obs, 'odc_deposits'), 'M', 'yoy'), "
                 "'cpi_yoy': series(obs, 'cpi_inflation_yoy')})\nd['real_credit_growth_approx'] = d.credit_yoy - d.cpi_yoy\n"
                 "d.dropna().tail(12).round(1)"),
        ("md", "## Bank comparison (FY2024) - different statement bases, not a ranking"),
        ("code", "from bankinsight.analytics.comparative_analysis import COMPARABILITY_WARNING, comparison_table\n"
                 "print(COMPARABILITY_WARNING)\nitems = pd.read_csv(path('processed') / 'bank_financials.csv')\n"
                 "comparison_table(items)[['bank_name', 'basis', 'entity', 'equity_to_assets_pct', 'loans_to_deposits_pct', "
                 "'roa_pct', 'car_pct']].round(1).sort_values('bank_name')"),
    ],
    "03_forecasting.ipynb": [
        ("md", "# 03 - Forecasting and evaluation\n**All forecasts are statistical estimates by BankInsight 360, not official "
               "Bank of Zambia, ZamStats or IMF projections.** Models are compared with a naive baseline in a rolling-origin "
               "backtest."),
        ("code", SETUP),
        ("code", "from bankinsight.analytics.forecasting import run_forecast\ns = series(obs, 'cpi_inflation_yoy')\n"
                 "s = s[s.index >= '2013-01-01']\nr = run_forecast(s, 'cpi_inflation_yoy', 'M')\nprint(r.summary())\nr.metrics.round(3)"),
        ("md", "Forecast with 80% intervals (estimate):"),
        ("code", "r.forecast.round(2)"),
        ("md", "## Backtest errors by horizon for the chosen model and the naive baseline"),
        ("code", "bt = r.backtest[r.backtest.model.isin([r.chosen_model, 'naive'])].copy()\nbt['abs_error'] = "
                 "(bt.actual - bt.forecast).abs()\nbt.pivot_table(index='step', columns='model', values='abs_error', "
                 "aggfunc='mean').round(2)"),
        ("md", "## Saved results for all configured series"),
        ("code", "import json\nsumm = json.load(open(path('forecasts') / 'forecast_summary.json'))\n"
                 "pd.DataFrame(summ['results'])[['id', 'n_obs', 'chosen_model', 'beats_baseline', 'rmse', 'baseline_rmse', "
                 "'smape']]"),
    ],
}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--execute", action="store_true")
    a = ap.parse_args()
    for name, cells in NOTEBOOKS.items():
        nb = nbf.v4.new_notebook()
        nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
        nb.cells = [nbf.v4.new_markdown_cell(c) if k == "md" else nbf.v4.new_code_cell(c) for k, c in cells]
        out = ROOT / "notebooks" / name
        if a.execute:
            from nbclient import NotebookClient

            NotebookClient(nb, timeout=600, kernel_name="python3", resources={"metadata": {"path": str(out.parent)}}).execute()
        nbf.write(nb, out)
        print("wrote", out.relative_to(ROOT))


if __name__ == "__main__":
    main()
