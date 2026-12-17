"""Bank comparison from published financial statements.

Comparability rules (shown on the dashboard):
- Statements use different bases: BoZ section 92 regulatory returns, abridged audited IFRS results and
  IFRS annual reports. Line items are not identical across bases (e.g. Zanaco: regulatory YTD net
  income 1,730,382 vs audited profit 1,793,357, ZMW thousands, 2024).
- Only figures for the same period end are compared. Group figures are labelled as such.
- Ratios (equity/assets, loans/deposits, ROA) are computed from the bank's own figures, so scale
  differences do not dominate; shares of the sample total are NOT market shares (the sample excludes
  most of Zambia's banks).
- No ranking is shown without these caveats.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

COMPARABILITY_WARNING = (
    "Figures come from different statement types (BoZ s.92 regulatory statements, abridged audited IFRS results, "
    "an IFRS annual report). Line items, consolidation (bank vs group) and audit status differ, so differences "
    "between banks may partly reflect reporting basis. The sample covers only banks whose statements could be "
    "downloaded and parsed; shares of the sample are not market shares.")

RATIO_DEFS = {
    "equity_to_assets_pct": ("shareholders_equity", "total_assets", "Shareholders' equity / total assets"),
    "loans_to_deposits_pct": ("net_loans", "customer_deposits", "Net loans / customer deposits"),
    "roa_pct": ("profit_after_tax", "total_assets", "Profit after tax / year-end total assets (not average assets)"),
    "car_pct": ("regulatory_capital", "risk_weighted_assets", "Regulatory capital / risk-weighted assets"),
}


def wide(items: pd.DataFrame, period_end: str) -> pd.DataFrame:
    f = items[items["period_end"].astype(str) == str(period_end)]
    w = f.pivot_table(index=["bank", "bank_name", "basis", "entity"], columns="field", values="value", aggfunc="first")
    return w.reset_index()


def comparison_table(items: pd.DataFrame, period_end: str = "2024-12-31") -> pd.DataFrame:
    w = wide(items, period_end)
    for col, (num, den, _) in RATIO_DEFS.items():
        if num in w and den in w:
            w[col] = 100 * w[num] / w[den].replace(0, np.nan)
        else:
            w[col] = np.nan
    for f in ("total_assets", "customer_deposits", "net_loans"):
        if f in w:
            w[f"{f}_share_of_sample_pct"] = 100 * w[f] / w[f].sum(skipna=True)
    return w


def growth_table(items: pd.DataFrame, field: str, start: str = "2023-12-31", end: str = "2024-12-31") -> pd.DataFrame:
    a = items[(items["field"] == field) & (items["period_end"].astype(str) == start)].set_index("bank")["value"]
    b = items[(items["field"] == field) & (items["period_end"].astype(str) == end)].set_index("bank")["value"]
    both = pd.concat([a.rename("start"), b.rename("end")], axis=1).dropna()
    both["growth_pct"] = 100 * (both["end"] / both["start"] - 1)
    return both.reset_index()
