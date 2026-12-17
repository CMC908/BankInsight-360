"""CSV exports (UTF-8 with BOM so Excel on Windows opens kwacha labels correctly)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from bankinsight.reporting.report_data import ReportContent
from bankinsight.utils.configuration import path


def export_dataframe(df: pd.DataFrame, name: str, folder: Path | None = None) -> Path:
    folder = folder or path("exports")
    out = folder / (name if name.endswith(".csv") else f"{name}.csv")
    df.to_csv(out, index=False, encoding="utf-8-sig")
    return out


def export_report(rc: ReportContent, folder: Path | None = None) -> list[Path]:
    folder = folder or path("reports")
    files = []
    for i, s in enumerate(rc.sections, 1):
        if s.table is not None and not s.table.empty:
            files.append(export_dataframe(s.table, f"{rc.kind}_{i:02d}", folder))
    return files
