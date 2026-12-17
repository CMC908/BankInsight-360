"""Assembles the content of each report type from processed data (shared by CSV, Excel and PDF)."""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from bankinsight.analytics.banking_indicators import executive_kpis
from bankinsight.analytics.comparative_analysis import COMPARABILITY_WARNING, comparison_table
from bankinsight.processing.transformations import series
from bankinsight.utils.configuration import all_indicators, path, read_yaml
from bankinsight.utils.file_utils import read_json, utc_now
from bankinsight.visualization.financial_tables import format_delta, format_value

DISCLAIMER = ("Compiled by BankInsight 360 from public sources (IMF, World Bank, Bank of Zambia, ZamStats, bank "
              "financial statements). Not an official publication of any of these institutions. Check figures against "
              "the original source before relying on them.")
REPORT_TYPES = ("monthly", "quarterly", "annual", "bank_comparison", "forecast_evaluation")


@dataclass
class Section:
    title: str
    text: str = ""
    table: pd.DataFrame | None = None


@dataclass
class ReportContent:
    kind: str
    title: str
    period_label: str
    generated_utc: str
    sections: list[Section] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def load_processed() -> tuple[pd.DataFrame, pd.DataFrame]:
    p = path("processed")
    obs = pd.read_parquet(p / "observations.parquet")
    items = pd.read_csv(p / "bank_financials.csv")
    return obs, items


def _kpi_table(obs: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame([{"Indicator": k.name, "Latest period": k.period, "Value": format_value(k.value, k.unit),
                          "Change": format_delta(k.delta, k.delta_kind) or "n/a", "Source": k.source_id,
                          "Status": k.status} for k in executive_kpis(obs)])


def _recent(obs: pd.DataFrame, ids: list[str], n: int, freq_label: str) -> pd.DataFrame:
    cat = all_indicators()
    rows = []
    for i in ids:
        s = series(obs, i)
        if s.empty:
            continue
        for d, v in s.iloc[-n:].items():
            rows.append({"Indicator": cat[i]["name"], "Period": str(pd.Period(d, "Q")) if freq_label == "Q" else d.strftime(freq_label), "Value": format_value(v, cat[i]["unit"])})
    if not rows:
        return pd.DataFrame()
    t = pd.DataFrame(rows)
    return t.pivot_table(index="Indicator", columns="Period", values="Value", aggfunc="first").reset_index()


def build(kind: str, obs: pd.DataFrame | None = None, items: pd.DataFrame | None = None) -> ReportContent:
    if kind not in REPORT_TYPES:
        raise ValueError(f"Unknown report type {kind}; choose from {REPORT_TYPES}")
    if obs is None or items is None:
        obs, items = load_processed()
    rc = ReportContent(kind, "", "", utc_now())
    rc.notes.append(DISCLAIMER)
    if kind == "monthly":
        ids = ["cpi_inflation_yoy", "cpi_inflation_mom", "zamstats_inflation", "xr_zmw_usd_avg", "policy_rate_month_end",
               "real_policy_rate", "odc_private_credit", "odc_deposits", "private_credit_to_deposits"]
        last = max(series(obs, i).index.max() for i in ids if not series(obs, i).empty)
        rc.title, rc.period_label = "Monthly Banking & Macro Brief", last.strftime("%B %Y")
        rc.sections += [Section("Headline indicators", "Each indicator shows its own latest available period.", _kpi_table(obs)),
                        Section("Last six months", "Monthly series; blanks mean the source has not published the month.",
                                _recent(obs, ids, 6, "%Y-%m"))]
    elif kind == "quarterly":
        ids = ["fsi_total_assets", "fsi_gross_loans", "fsi_customer_deposits", "npl_ratio", "capital_adequacy_ratio",
               "tier1_ratio", "return_on_assets", "return_on_equity", "liquid_assets_to_total_assets", "loans_to_deposits",
               "fx_loans_share", "cost_to_income"]
        last = series(obs, "npl_ratio").index.max()
        rc.title, rc.period_label = "Quarterly Banking Sector Report", str(pd.Period(last, "Q"))
        rc.sections += [Section("Banking-sector soundness (last 5 quarters)",
                                "IMF Financial Soundness Indicators data reported by the Bank of Zambia; ratios computed by "
                                "BankInsight 360 with IMF FSI Guide formulas.", _recent(obs, ids, 5, "Q"))]
    elif kind == "annual":
        ids = ["wb_gdp_growth", "wb_inflation", "wb_private_credit_gdp", "wb_broad_money_gdp", "wb_npl_ratio",
               "fas_bank_deposits_gdp", "fas_bank_loans_gdp", "fas_branches_per_100k", "fas_atms_per_100k",
               "fas_mm_accounts_active_per_1000", "wb_account_ownership"]
        last = series(obs, "fas_bank_deposits_gdp").index.max()
        rc.title, rc.period_label = "Annual Financial Sector Overview", str(last.year)
        rc.sections += [Section("Annual indicators (last 5 years)", "World Bank WDI/Global Findex and IMF FAS.",
                                _recent(obs, ids, 5, "%Y"))]
    elif kind == "bank_comparison":
        t = comparison_table(items)
        cols = ["bank_name", "basis", "entity", "total_assets", "customer_deposits", "net_loans", "profit_after_tax",
                "equity_to_assets_pct", "loans_to_deposits_pct", "roa_pct", "car_pct"]
        t = t[[c for c in cols if c in t]].sort_values("bank_name")
        t["basis"] = t["basis"].map({"boz_s92_regulatory": "BoZ s.92 (regulatory)", "ifrs_audited_summary": "IFRS audited summary", "ifrs_annual_report": "IFRS annual report"})
        for c in ("total_assets", "customer_deposits", "net_loans", "profit_after_tax"):
            if c in t:
                t[c] = (t[c] / 1000).round(0)
        t = t.rename(columns={"bank_name": "Bank", "basis": "Statement basis", "entity": "Entity",
                              "total_assets": "Total assets (K mn)", "customer_deposits": "Deposits (K mn)",
                              "net_loans": "Net loans (K mn)", "profit_after_tax": "Profit after tax (K mn)",
                              "equity_to_assets_pct": "Equity / assets %", "loans_to_deposits_pct": "Loans / deposits %",
                              "roa_pct": "ROA % (year-end assets)", "car_pct": "Capital adequacy %"})
        rc.title, rc.period_label = "Bank Comparison (published statements)", "31 December 2024"
        rc.sections += [Section("Comparability", COMPARABILITY_WARNING),
                        Section("Key figures and ratios", "Kwacha millions; ratios in percent. Sorted alphabetically, not ranked.",
                                t.round(2))]
        unavailable = read_yaml("bank_reports.yaml").get("unavailable", [])
        if unavailable:
            rc.sections.append(Section("Banks not included", "\n".join(f"{u['bank_name']}: {u['reason']}" for u in unavailable)))
    elif kind == "forecast_evaluation":
        fpath = path("forecasts") / "forecast_summary.json"
        if not fpath.exists():
            raise FileNotFoundError("Run scripts/update_data.py (or bankinsight.analytics.run_forecasts) first")
        summ = read_json(fpath)
        rows = [{"Series": s["indicator_id"], "Obs": s["n_obs"], "Training window": s["train"],
                 "Chosen model": s["chosen_model"], "RMSE": s["rmse"], "Naive RMSE": s["baseline_rmse"],
                 "sMAPE %": s["smape"], "Beats naive": "yes" if s["beats_baseline"] else "no"} for s in summ["results"]]
        skipped = pd.DataFrame(summ.get("skipped", []))
        rc.title, rc.period_label = "Forecast Evaluation", summ["generated_utc"][:10]
        rc.sections += [Section("Important", summ["label"]),
                        Section("Rolling-origin backtest results", "Metrics on the original scale over all folds and horizons.",
                                pd.DataFrame(rows))]
        if not skipped.empty:
            rc.sections.append(Section("Series not forecast", "", skipped))
    return rc
