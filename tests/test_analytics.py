"""Financial ratios, KPIs, comparisons and correlations on SYNTHETIC data."""

import pandas as pd
import pytest
from conftest import make_obs

from bankinsight.analytics.banking_indicators import kpi
from bankinsight.analytics.comparative_analysis import comparison_table, growth_table
from bankinsight.analytics.financial_ratios import compute_derived, ratio
from bankinsight.analytics.trend_analysis import correlation
from bankinsight.processing.cleaning import clean_observations
from bankinsight.processing.standardization import UnitMismatchError


def test_ratio_formulas(synthetic_quarterly_fsi):
    npl = ratio(synthetic_quarterly_fsi, "fsi_npl", "fsi_gross_loans")
    assert npl.iloc[0] == pytest.approx(10.0)  # 10 / 100
    d = compute_derived(synthetic_quarterly_fsi)
    car = d[d.indicator_id == "capital_adequacy_ratio"]
    assert car["value"].round(6).unique().tolist() == [20.0]  # 30 / 150
    assert set(d["source_id"]) == {"derived"} and d["note"].str.contains("formula").all()


def test_ratio_only_on_matching_periods(synthetic_quarterly_fsi):
    obs = synthetic_quarterly_fsi[~((synthetic_quarterly_fsi.indicator_id == "fsi_gross_loans")
                                    & (synthetic_quarterly_fsi.period == "2024Q4"))]
    npl = ratio(obs, "fsi_npl", "fsi_gross_loans")
    assert pd.Timestamp("2024-12-31") not in npl.index and len(npl) == 7


def test_ratio_refuses_mixed_units(synthetic_quarterly_fsi):
    bad = synthetic_quarterly_fsi.copy()
    bad.loc[bad.indicator_id == "fsi_gross_loans", "unit"] = "ZMW_MN"
    with pytest.raises(UnitMismatchError):
        ratio(bad, "fsi_npl", "fsi_gross_loans")


def test_kpi_growth_and_change(synthetic_quarterly_fsi):
    k = kpi(synthetic_quarterly_fsi, "fsi_total_assets", "growth")
    assert k.period == "2024Q4" and k.comparison_period == "2023Q4"
    assert k.delta == pytest.approx(100 * (470 / 430 - 1))
    obs = clean_observations(make_obs("boz_policy_rate", "PCT", "E", ["2025-02-01", "2025-05-01"], [14.0, 14.5]))
    obs["quality_flag"] = "ok"
    k2 = kpi(obs, "boz_policy_rate", "change")
    assert k2.delta == pytest.approx(0.5) and "previous decision" in k2.delta_kind


def test_bank_comparison_ratios_and_shares():
    """SYNTHETIC bank line items."""
    rows = []
    for bank, ta, dep, loans, eq in [("a", 1000, 800, 400, 100), ("b", 3000, 2000, 1500, 300)]:
        for f, v in [("total_assets", ta), ("customer_deposits", dep), ("net_loans", loans), ("shareholders_equity", eq)]:
            rows.append({"bank": bank, "bank_name": bank.upper(), "basis": "boz_s92_regulatory", "entity": "bank",
                         "period_end": "2024-12-31", "field": f, "value": v})
    rows.append({"bank": "a", "bank_name": "A", "basis": "boz_s92_regulatory", "entity": "bank", "period_end": "2023-12-31",
                 "field": "total_assets", "value": 800})
    items = pd.DataFrame(rows)
    t = comparison_table(items).set_index("bank")
    assert t.loc["a", "equity_to_assets_pct"] == pytest.approx(10.0)
    assert t.loc["b", "loans_to_deposits_pct"] == pytest.approx(75.0)
    assert t["total_assets_share_of_sample_pct"].sum() == pytest.approx(100.0)
    assert t["car_pct"].isna().all()  # inputs not published -> not computed
    g = growth_table(items, "total_assets")
    assert list(g["bank"]) == ["a"] and g["growth_pct"].iloc[0] == pytest.approx(25.0)


def test_correlation_requires_overlap():
    idx = pd.date_range("2020-01-31", periods=30, freq="ME")
    panel = pd.DataFrame({"x": range(30), "y": [2 * i for i in range(30)], "z": [None] * 25 + [1, 2, 3, 4, 5]}, index=idx)
    corr, pairs = correlation(panel.astype(float), min_pairs=12)
    assert corr.loc["x", "y"] == pytest.approx(1.0) and pd.isna(corr.loc["x", "z"]) and pairs.loc["x", "z"] == 5


def test_linear_trend():
    from bankinsight.analytics.trend_analysis import linear_trend

    idx = pd.date_range("2020-12-31", periods=5, freq="YE")
    t = linear_trend(pd.Series([1.0, 3.0, 5.0, 7.0, 9.0], index=idx))
    assert t["slope_per_year"] == pytest.approx(2.0, rel=0.01) and t["r2"] == pytest.approx(1.0)
