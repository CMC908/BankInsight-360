"""Ingestion parsers, tested on SYNTHETIC inputs (tests/fixtures) - no network access."""

import pandas as pd
import pytest
from conftest import FIXTURES

from bankinsight.ingestion import bank_reports_loader as br
from bankinsight.ingestion.boz_loader import parse_datetime, parse_view
from bankinsight.ingestion.imf_loader import parse_sdmx, select_series
from bankinsight.ingestion.worldbank_loader import parse_wb
from bankinsight.ingestion.zamstats_loader import clean_text, extract, resolve


def test_sdmx_parse_drops_missing_values():
    series = parse_sdmx((FIXTURES / "synthetic_imf_sdmx.xml").read_bytes())
    assert len(series) == 4
    first = series[0]
    assert first["key"]["INDICATOR"] == "TA_A"
    assert first["obs"] == [("2024-Q1", 1000.0), ("2024-Q2", 1100.0)]  # NaN dropped, not zero


def test_select_series_requires_totals_for_unlisted_dimensions():
    series = parse_sdmx((FIXTURES / "synthetic_imf_sdmx.xml").read_bytes())
    s = select_series(series, {"dataflow": "FSIBSIS", "INDICATOR": "NPF4", "SECTOR": "S12CFSI", "TYPE_OF_TRANSFORMATION": "XDC"})
    assert s["key"]["COUNTERPARTY_SECTOR"] == "_T" and s["obs"][0][1] == 50.0
    usd = select_series(series, {"INDICATOR": "TA_A", "TYPE_OF_TRANSFORMATION": "USD"})
    assert usd["obs"][0][1] == 40.0
    assert select_series(series, {"INDICATOR": "DOES_NOT_EXIST"}) is None


def test_select_series_ambiguous_raises():
    dup = [{"key": {"INDICATOR": "X"}, "obs": [("2024", 1.0)]}, {"key": {"INDICATOR": "X"}, "obs": [("2024", 2.0)]}]
    with pytest.raises(ValueError):
        select_series(dup, {"INDICATOR": "X"})


def test_worldbank_parse_and_empty_response():
    payload = [{"lastupdated": "2026-01-01"},
               [{"date": "2024", "value": 1.5, "indicator": {"value": "Synthetic"}},
                {"date": "2023", "value": None, "indicator": {"value": "Synthetic"}}]]
    f, meta = parse_wb(payload)
    assert list(f["period"]) == ["2024"] and f["value"].iloc[0] == 1.5
    assert meta["indicator_name"] == "Synthetic"
    empty, meta = parse_wb([{"message": [{"key": "Invalid value"}]}])
    assert empty.empty


def test_boz_view_dates_and_conflicts():
    rows = [{"d": '<time datetime="2026-02-01T10:00:00Z">x</time>', "v": "14.5"},
            {"d": '<time datetime="2026-05-01T10:00:00Z">x</time>', "v": "14.5%"}]
    f = parse_view(rows, "d", "v")
    assert list(f["period"]) == ["2026-02-01", "2026-05-01"]
    assert parse_datetime('<time datetime="2026-02-01T23:30:00Z">').strftime("%Y-%m-%d") == "2026-02-02"  # Lusaka UTC+2
    with pytest.raises(ValueError):
        parse_view(rows + [{"d": '<time datetime="2026-05-01T12:00:00Z">', "v": "15"}], "d", "v")
    daily = parse_view(rows + [{"d": '<time datetime="2026-05-01T12:00:00Z">', "v": "15"}], "d", "v", daily_last=True)
    assert daily.set_index("period").loc["2026-05-01", "value"] == 15.0


def test_zamstats_extraction_cleaning_and_conflicts():
    assert clean_text("<b>1 6 . 5</b> percent") == "16.5 percent"
    posts = [{"link": "p1", "date": "2026-01-01", "content": {"rendered":
              "The annual inflation rate for December 2025 was 11.2 percent. Annual food inflation for December 2025 "
              "was recorded at 13.0 percent. Annual inflation for December 2024 was 200 people"}},
             {"link": "p2", "date": "2026-02-01", "content": {"rendered": "Annual inflation for December 2025 was 11.3 percent"}}]
    st = extract(posts)
    assert set(st["kind"]) == {"headline", "food"}
    ok, conflicts = resolve(st)
    assert not ((ok["kind"] == "headline") & (ok["period"] == "2025-12")).any()  # conflicting -> not used
    assert len(conflicts) == 2
    assert ok.set_index(["kind", "period"]).loc[("food", "2025-12"), "value"] == 13.0


@pytest.mark.parametrize("token,expected", [("1,234", 1234.0), ("(518,315)", -518315.0), ("1 834 302", 1834302.0),
                                            ("53.31%", 53.31)])
def test_parse_number(token, expected):
    assert br.parse_number(token) == expected


def test_repair_split_numbers():
    assert br.repair_split_numbers("Total Assets 2 2,987,052") == "Total Assets 22,987,052"
    assert br.repair_split_numbers("Capital 3 ,234,373") == "Capital 3,234,373"
    assert br.repair_split_numbers("Income 241,734 8 27,484") == "Income 241,734 827,484"
    # Known limitation, which is why the repair is opt-in per report: a note number before a value is merged.
    assert br.repair_split_numbers("Note 12 1,000") == "Note 121,000"
    assert br.repair_split_numbers("Plain 1,234,567") == "Plain 1,234,567"


def test_extract_report_columns_and_ambiguity():
    """SYNTHETIC statement lines in the layout of a two-column s.92 statement."""
    report = {"id": "synthetic", "bank": "syn", "bank_name": "Synthetic Bank", "basis": "boz_s92_regulatory",
              "entity": "bank", "url": "file://synthetic", "unit": "ZMW_TH", "periods": {"2024-12-31": 0, "2023-12-31": 1},
              "rules": {"total_assets": r"^TOTAL ASSETS(?=\s)", "profit_after_tax": r"^Profit for the year(?=\s)",
                        "missing": r"^Nothing here"}}
    lines = [(1, "   TOTAL ASSETS        1,500    (1,200)"), (1, "Profit for the year   100   90"),
             (2, "Profit for the year   100   95")]
    f, problems = br.extract_report(report, lines)
    v = f.set_index(["field", "period_end"])["value"]
    assert v[("total_assets", "2024-12-31")] == 1500 and v[("total_assets", "2023-12-31")] == -1200
    assert any("missing" in p for p in problems)
    assert any("2 different lines" in p for p in problems)
    assert (f["evidence"].str.len() > 0).all() and set(f["unit"]) == {"ZMW_TH"}


def test_bank_reports_config_is_complete():
    from bankinsight.utils.configuration import bank_reports

    cfg = bank_reports()
    for r in cfg["reports"]:
        assert r["url"].startswith("https://")
        assert r["basis"] in ("boz_s92_regulatory", "ifrs_audited_summary", "ifrs_annual_report")
        assert r["rules"] and r["periods"]
    ref = pd.read_csv(FIXTURES.parents[1] / "data" / "external" / "bank_report_verification.csv")
    assert ref["checked_against"].notna().all()


def test_inconsistent_policy_decisions_are_flagged_not_corrected():
    """SYNTHETIC records shaped like the BoZ view: one meeting listed twice with different values."""
    from bankinsight.ingestion.boz_loader import inconsistent_decisions

    def rec(dt, val, desc, nxt):
        return {"d": f'<time datetime="{dt}T12:00:00Z">', "v": val, "monetary_policy_rate_description": f"<p>{desc}</p>",
                "next_update": nxt}

    rows = [rec("2030-02-16", "9.00", "Rate - February 2030", "May 2031 "),
            rec("2030-02-17", "8.50", "Rate - February 2030", "May 2030 "),
            rec("2030-11-24", "9.00", "Rate - November 2030", "February 2030 ")]  # typo in next_update only
    flagged = inconsistent_decisions(rows, "d", "v")
    assert list(flagged) == ["2030-02-16"] and "Excluded, not corrected" in flagged["2030-02-16"]
