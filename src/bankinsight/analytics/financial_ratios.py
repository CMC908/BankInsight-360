"""Derived indicators (financial ratios) computed from source series.

Formulas follow the IMF Financial Soundness Indicators Compilation Guide (2019) where applicable and are
listed in config/indicators.yaml (``derived``) and docs/methodology.md:

    npl_ratio                      = 100 * nonperforming loans / gross loans
    capital_adequacy_ratio         = 100 * regulatory capital / risk-weighted assets
    tier1_ratio                    = 100 * tier 1 capital / risk-weighted assets
    return_on_assets               = 100 * annualized net income after tax / average total assets
    return_on_equity               = 100 * annualized net income after tax / average capital and reserves
    liquid_assets_to_total_assets  = 100 * liquid assets / total assets
    liquid_assets_to_st_liabilities= 100 * liquid assets / short-term liabilities
    loans_to_deposits              = 100 * gross loans / customer deposits
    fx_loans_share                 = 100 * foreign-currency loans / gross loans
    cost_to_income                 = 100 * noninterest expenses / gross income
    nii_share                      = 100 * net interest income / gross income
    odc_deposits                   = transferable deposits + other deposits (broad money)
    private_credit_to_deposits     = 100 * claims on private sector / odc_deposits
    policy_rate_month_end          = last policy decision on or before each month end
    real_policy_rate               = policy_rate_month_end - CPI year-on-year inflation

Numerator and denominator must be observed for the same period (same period_end); otherwise the ratio
is not computed for that period. Units are checked before any arithmetic.
"""

from __future__ import annotations

import pandas as pd

from bankinsight.processing.standardization import require_same_unit
from bankinsight.processing.transformations import series, step_to_month_end
from bankinsight.utils.configuration import all_indicators, derived_indicators

RATIOS: dict[str, tuple[str, str]] = {
    "npl_ratio": ("fsi_npl", "fsi_gross_loans"),
    "capital_adequacy_ratio": ("fsi_regulatory_capital", "fsi_rwa"),
    "tier1_ratio": ("fsi_tier1_capital", "fsi_rwa"),
    "return_on_assets": ("fsi_net_income_annualized", "fsi_average_total_assets"),
    "return_on_equity": ("fsi_net_income_annualized", "fsi_average_capital"),
    "liquid_assets_to_total_assets": ("fsi_liquid_assets", "fsi_total_assets"),
    "liquid_assets_to_st_liabilities": ("fsi_liquid_assets", "fsi_short_term_liabilities"),
    "loans_to_deposits": ("fsi_gross_loans", "fsi_customer_deposits"),
    "fx_loans_share": ("fsi_fx_loans", "fsi_gross_loans"),
    "cost_to_income": ("fsi_noninterest_expenses", "fsi_gross_income"),
    "nii_share": ("fsi_net_interest_income", "fsi_gross_income"),
}


def _unit_of(obs: pd.DataFrame, ind: str) -> str:
    u = obs.loc[obs["indicator_id"] == ind, "unit"].unique()
    return u[0] if len(u) else all_indicators()[ind]["unit"]


def ratio(obs: pd.DataFrame, num: str, den: str) -> pd.Series:
    """100 * num / den on matching periods only."""
    require_same_unit(_unit_of(obs, num), _unit_of(obs, den))
    a, b = series(obs, num), series(obs, den)
    both = pd.concat([a.rename("a"), b.rename("b")], axis=1, join="inner")
    both = both[both["b"] != 0]
    return 100 * both["a"] / both["b"]


def _rows(s: pd.Series, ind: str, inputs: list[str], obs: pd.DataFrame) -> pd.DataFrame:
    spec = derived_indicators()[ind]
    freq = spec["frequency"]
    s = s.dropna()
    labels = {"Q": lambda d: str(pd.Period(d, "Q")), "M": lambda d: d.strftime("%Y-%m"), "A": lambda d: str(d.year)}[freq]
    src = sorted(set(obs.loc[obs["indicator_id"].isin(inputs), "source_id"]))
    return pd.DataFrame({
        "indicator_id": ind, "period": [labels(d) for d in s.index], "frequency": freq, "value": s.to_numpy(),
        "unit": spec["unit"], "source_id": "derived", "source_series": "derived from " + ", ".join(inputs),
        "note": f"formula: {spec['formula']}; inputs from {', '.join(src)}",
        "period_start": [pd.Period(d, {"Q": "Q", "M": "M", "A": "Y"}[freq]).start_time for d in s.index],
        "period_end": s.index, "quality_flag": "ok",
    })


def compute_derived(obs: pd.DataFrame) -> pd.DataFrame:
    """All derived indicators as observation rows (same columns as validated observations)."""
    frames = []
    for ind, (num, den) in RATIOS.items():
        if series(obs, num).empty or series(obs, den).empty:
            continue
        frames.append(_rows(ratio(obs, num, den), ind, [num, den], obs))

    t, o = series(obs, "odc_transferable_deposits"), series(obs, "odc_other_deposits")
    if not t.empty and not o.empty:
        require_same_unit(_unit_of(obs, "odc_transferable_deposits"), _unit_of(obs, "odc_other_deposits"))
        dep = pd.concat([t, o], axis=1, join="inner").sum(axis=1)
        frames.append(_rows(dep, "odc_deposits", ["odc_transferable_deposits", "odc_other_deposits"], obs))
        pc = series(obs, "odc_private_credit")
        both = pd.concat([pc.rename("a"), dep.rename("b")], axis=1, join="inner")
        frames.append(_rows(100 * both["a"] / both["b"], "private_credit_to_deposits",
                            ["odc_private_credit", "odc_transferable_deposits", "odc_other_deposits"], obs))

    pol = series(obs, "boz_policy_rate")
    if not pol.empty:
        last_complete_month = pd.Timestamp.today().normalize() - pd.offsets.MonthEnd(1)
        m = step_to_month_end(pol, pol.index.min(), last_complete_month).dropna()
        frames.append(_rows(m, "policy_rate_month_end", ["boz_policy_rate"], obs))
        infl = series(obs, "cpi_inflation_yoy")
        both = pd.concat([m.rename("p"), infl.rename("i")], axis=1, join="inner").dropna()
        frames.append(_rows(both["p"] - both["i"], "real_policy_rate", ["boz_policy_rate", "cpi_inflation_yoy"], obs))
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
