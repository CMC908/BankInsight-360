"""Shared fixtures. All data built here is SYNTHETIC (invented values for testing only)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
FIXTURES = ROOT / "tests" / "fixtures"


def make_obs(indicator_id: str, unit: str, frequency: str, periods: list[str], values: list[float],
             source_id: str = "synthetic_test") -> pd.DataFrame:
    """SYNTHETIC observations in the pipeline's raw format."""
    return pd.DataFrame({"indicator_id": indicator_id, "period": periods, "frequency": frequency, "value": values,
                         "unit": unit, "source_id": source_id, "source_series": "SYNTHETIC", "note": "synthetic test data"})


@pytest.fixture
def synthetic_quarterly_fsi() -> pd.DataFrame:
    """SYNTHETIC quarterly banking data (invented, internally consistent)."""
    from bankinsight.processing.cleaning import clean_observations

    q = [f"{y}-Q{i}" for y in (2023, 2024) for i in (1, 2, 3, 4)]
    frames = [
        make_obs("fsi_npl", "ZMW", "Q", q, [10, 11, 12, 13, 12, 11, 10, 9]),
        make_obs("fsi_gross_loans", "ZMW", "Q", q, [100, 110, 120, 130, 140, 150, 160, 170]),
        make_obs("fsi_regulatory_capital", "ZMW", "Q", q, [30] * 8),
        make_obs("fsi_rwa", "ZMW", "Q", q, [150] * 8),
        make_obs("fsi_total_assets", "ZMW", "Q", q, [400, 410, 420, 430, 440, 450, 460, 470]),
        make_obs("fsi_customer_deposits", "ZMW", "Q", q, [200] * 8),
    ]
    obs = clean_observations(pd.concat(frames, ignore_index=True))
    obs["quality_flag"] = "ok"
    return obs


@pytest.fixture
def synthetic_monthly_series() -> pd.Series:
    """SYNTHETIC monthly series: trend + seasonality + noise (seeded)."""
    rng = np.random.default_rng(42)
    idx = pd.date_range("2015-01-31", periods=120, freq="ME")
    t = np.arange(120)
    return pd.Series(100 + 0.5 * t + 5 * np.sin(2 * np.pi * t / 12) + rng.normal(0, 1, 120), index=idx, name="synthetic")
