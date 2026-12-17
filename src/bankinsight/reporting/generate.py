"""Generate every report type in PDF, Excel and CSV."""

from __future__ import annotations

from pathlib import Path

from bankinsight.reporting import csv_export, excel_export, pdf_reports
from bankinsight.reporting.report_data import REPORT_TYPES, build, load_processed


def generate(kind: str, formats: tuple[str, ...] = ("pdf", "xlsx", "csv")) -> list[Path]:
    obs, items = load_processed()
    rc = build(kind, obs, items)
    out: list[Path] = []
    if "pdf" in formats:
        out.append(pdf_reports.write_report(rc))
    if "xlsx" in formats:
        out.append(excel_export.write_report(rc))
    if "csv" in formats:
        out += csv_export.export_report(rc)
    return out


def generate_all() -> list[Path]:
    files: list[Path] = []
    for k in REPORT_TYPES:
        files += generate(k)
    return files
