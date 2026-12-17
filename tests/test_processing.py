"""Cleaning, standardisation, validation and transformations on SYNTHETIC data."""

import numpy as np
import pandas as pd
import pytest
from conftest import make_obs

from bankinsight.processing.cleaning import PeriodError, clean_observations, parse_period, to_number
from bankinsight.processing.standardization import UnitMismatchError, convert, rebase_old_kwacha_fx, require_same_unit
from bankinsight.processing.transformations import (
    cagr,
    change,
    growth,
    missing_periods,
    rolling_mean,
    step_to_month_end,
    to_annual,
)
from bankinsight.processing.validation import validate


@pytest.mark.parametrize("label,freq,std,end", [("2024", "A", "2024", "2024-12-31"), ("2024-Q2", "Q", "2024Q2", "2024-06-30"),
                                                ("2024Q4", "Q", "2024Q4", "2024-12-31"), ("2024-M02", "M", "2024-02", "2024-02-29"),
                                                ("2024-11", "M", "2024-11", "2024-11-30"), ("2026-09-30", "E", "2026-09-30", "2026-09-30")])
def test_parse_period(label, freq, std, end):
    s, _, e = parse_period(label, freq)
    assert s == std and e == pd.Timestamp(end)


def test_parse_period_rejects_wrong_frequency():
    with pytest.raises(PeriodError):
        parse_period("2024-Q1", "M")
    with pytest.raises(PeriodError):
        parse_period("2024-13", "M")


def test_to_number():
    assert to_number("(1,234.5)") == -1234.5 and np.isnan(to_number("-")) and to_number("12.5%") == 12.5


def test_clean_drops_missing_values_without_filling():
    raw = make_obs("cpi_inflation_yoy", "PCT", "M", ["2024-01", "2024-02", "2024-03"], [10.0, None, "11.5"])
    c = clean_observations(raw)
    assert list(c["period"]) == ["2024-01", "2024-03"]


def test_unit_conversion_and_mismatch():
    assert convert(1.5, "ZMW_BN", "ZMW_MN") == pytest.approx(1500)
    assert convert(2_000_000.0, "ZMW", "ZMW_MN") == pytest.approx(2)
    with pytest.raises(UnitMismatchError):
        convert(1.0, "PCT", "ZMW")
    with pytest.raises(UnitMismatchError):
        require_same_unit("ZMW", "ZMW_TH")


def test_rebase_only_when_old_kwacha_detected():
    raw = make_obs("xr_zmw_usd_avg", "ZMW_PER_USD", "M", ["2012-11", "2012-12", "2013-01"], [5100.0, 5200.0, 5.2])
    obs, n = rebase_old_kwacha_fx(clean_observations(raw))
    assert n == 2 and obs["value"].iloc[0] == pytest.approx(5.1) and "rebasing" in obs["note"].iloc[0]
    already = make_obs("xr_zmw_usd_avg", "ZMW_PER_USD", "M", ["2012-12", "2013-01"], [5.2, 5.3])
    _, n2 = rebase_old_kwacha_fx(clean_observations(already))
    assert n2 == 0


def test_validation_flags_conflicts_units_ranges_and_gaps():
    raw = pd.concat([
        make_obs("cpi_inflation_yoy", "PCT", "M", ["2024-01", "2024-01", "2024-02", "2024-05"], [10, 11, 12, 13]),
        make_obs("npl_ratio", "ZMW", "Q", ["2024-Q1"], [5]),  # wrong unit
        make_obs("wb_npl_ratio", "PCT", "A", ["2024"], [2500]),  # out of range (PCT allows -100..1000)
    ], ignore_index=True)
    obs, issues = validate(clean_observations(raw))
    flags = obs.set_index(["indicator_id", "period"])["quality_flag"]
    assert (obs[(obs.indicator_id == "cpi_inflation_yoy") & (obs.period == "2024-01")]["quality_flag"]
            == "excluded:conflicting_duplicate").all()
    assert flags[("npl_ratio", "2024Q1")] == "excluded:unit_mismatch"
    assert flags[("wb_npl_ratio", "2024")] == "excluded:out_of_range"
    gaps = issues[issues["check"] == "gaps"]
    assert "2 missing" in gaps["detail"].iloc[0]
    assert len(obs) == len(raw)  # nothing deleted, only flagged


def test_growth_matches_dates_not_rows():
    idx = pd.to_datetime(["2023-03-31", "2023-06-30", "2024-03-31", "2024-09-30"])  # 2023Q3 missing
    s = pd.Series([100.0, 110.0, 120.0, 130.0], index=idx, name="x")
    g = growth(s, "Q", "yoy")
    assert g.iloc[2] == pytest.approx(20.0)
    assert np.isnan(g.iloc[3])  # no 2023Q3 -> no value, never compared with another quarter
    assert change(s, "Q", "yoy").iloc[2] == pytest.approx(20.0)
    with pytest.raises(ValueError):
        growth(s, "A", "qoq")


def test_missing_periods_and_rolling_mean_with_gap():
    idx = pd.to_datetime(["2024-01-31", "2024-02-29", "2024-04-30", "2024-05-31", "2024-06-30"])
    s = pd.Series([1.0, 2.0, 4.0, 5.0, 6.0], index=idx)
    assert missing_periods(s, "M") == [pd.Timestamp("2024-03-31")]
    r = rolling_mean(s, "M", 3)
    assert np.isnan(r.loc["2024-04-30"]) and r.loc["2024-06-30"] == pytest.approx(5.0)


def test_step_function_and_annualisation():
    ev = pd.Series([9.0, 10.5], index=pd.to_datetime(["2024-02-15", "2024-05-20"]))
    m = step_to_month_end(ev, pd.Timestamp("2024-01-01"), pd.Timestamp("2024-06-30"))
    assert np.isnan(m.iloc[0]) and m.iloc[1] == 9.0 and m.iloc[4] == 10.5
    q = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0], index=pd.to_datetime(["2023-03-31", "2023-06-30", "2023-09-30", "2023-12-31",
                                                                   "2024-03-31"]))
    a = to_annual(q, "Q", "last")
    assert list(a.index.year) == [2023] and a.iloc[0] == 4.0  # 2024 incomplete -> excluded
    assert cagr(pd.Series([100.0, 121.0], index=pd.to_datetime(["2020-12-31", "2022-12-31"]))) == pytest.approx(10.0, abs=0.05)
