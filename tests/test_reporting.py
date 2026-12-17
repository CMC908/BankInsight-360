"""Report generation (PDF, Excel, CSV) from SYNTHETIC data, plus display formatting."""

import pandas as pd
import pytest
from openpyxl import load_workbook

from bankinsight.reporting import csv_export, excel_export, pdf_reports
from bankinsight.reporting.report_data import DISCLAIMER, build
from bankinsight.visualization.financial_tables import format_delta, format_value, format_zmw


def _items():
    rows = []
    for bank, name, ta in [("absa", "Absa Bank Zambia Plc", 1000.0), ("scbz", "Standard Chartered Bank Zambia Plc", 500.0)]:
        for f, v in [("total_assets", ta), ("customer_deposits", ta * 0.8), ("net_loans", ta * 0.4),
                     ("shareholders_equity", ta * 0.1), ("profit_after_tax", ta * 0.03)]:
            rows.append({"report_id": f"{bank}_syn", "bank": bank, "bank_name": name, "basis": "boz_s92_regulatory",
                         "entity": "bank", "period_end": "2024-12-31", "field": f, "value": v, "unit": "ZMW_TH"})
    return pd.DataFrame(rows)


def test_format_zmw_and_values():
    assert format_zmw(1_234_000_000) == "K 1.23 bn"
    assert format_zmw(-5_500_000) == "-K 5.50 mn"
    assert format_value(1500.0, "ZMW_TH") == "K 1.50 mn"
    assert format_value(12.345, "PCT") == "12.35%"
    assert format_value(26.5, "ZMW_PER_USD") == "K 26.50 per USD"
    assert format_delta(0.25, "pp yoy") == "+0.25 pp yoy" and format_delta(None, "") is None


def test_bank_comparison_report_all_formats(tmp_path, synthetic_quarterly_fsi):
    rc = build("bank_comparison", synthetic_quarterly_fsi, _items())
    assert DISCLAIMER in rc.notes and any("Comparability" == s.title for s in rc.sections)
    pdf = pdf_reports.write_report(rc, tmp_path / "r.pdf")
    assert pdf.read_bytes()[:5] == b"%PDF-" and pdf.stat().st_size > 2000
    xlsx = excel_export.write_report(rc, tmp_path / "r.xlsx")
    wb = load_workbook(xlsx)
    assert "Cover" in wb.sheetnames and "Sources" in wb.sheetnames and len(wb.sheetnames) >= 3
    csvs = csv_export.export_report(rc, tmp_path)
    t = pd.read_csv(csvs[0], encoding="utf-8-sig")
    assert t["Bank"].tolist() == ["Absa Bank Zambia Plc", "Standard Chartered Bank Zambia Plc"]
    assert t["Total assets (K mn)"].tolist() == [1.0, 0.0]  # 1,000 and 500 thousand kwacha, rounded to K mn


def test_quarterly_report(tmp_path, synthetic_quarterly_fsi):
    from bankinsight.analytics.financial_ratios import compute_derived

    obs = pd.concat([synthetic_quarterly_fsi, compute_derived(synthetic_quarterly_fsi)], ignore_index=True)
    rc = build("quarterly", obs, _items())
    assert rc.period_label == "2024Q4"
    assert not rc.sections[0].table.empty
    assert pdf_reports.write_report(rc, tmp_path / "q.pdf").exists()


def test_unknown_report_type():
    with pytest.raises(ValueError):
        build("weekly", pd.DataFrame(), pd.DataFrame())
