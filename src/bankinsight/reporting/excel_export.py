"""Excel reports: one sheet per table, a cover sheet with notes and a Sources sheet."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from bankinsight.reporting.report_data import ReportContent
from bankinsight.utils.configuration import path, sources

HEADER_FILL = PatternFill("solid", fgColor="1F5F8B")


def _style(ws, df: pd.DataFrame, start_row: int) -> None:
    for j, col in enumerate(df.columns, 1):
        c = ws.cell(row=start_row, column=j)
        c.font, c.fill = Font(bold=True, color="FFFFFF"), HEADER_FILL
        width = max([len(str(col))] + [len(str(v)) for v in df[col].head(200)]) + 2
        ws.column_dimensions[get_column_letter(j)].width = min(max(width, 10), 60)
    ws.freeze_panes = ws.cell(row=start_row + 1, column=1)


def write_report(rc: ReportContent, out: Path | None = None) -> Path:
    out = out or path("reports") / f"bankinsight_{rc.kind}_report.xlsx"
    with pd.ExcelWriter(out, engine="openpyxl") as xw:
        cover = pd.DataFrame({"Item": ["Report", "Period", "Generated (UTC)"] + [f"Note {i}" for i in range(1, len(rc.notes) + 1)],
                              "Value": [rc.title, rc.period_label, rc.generated_utc] + rc.notes})
        cover.to_excel(xw, sheet_name="Cover", index=False)
        used = set()
        for i, s in enumerate(rc.sections, 1):
            if s.table is None or s.table.empty:
                continue
            name = f"{i:02d} {s.title}"[:31].replace("/", "-").replace(":", "")
            while name in used:
                name = name[:28] + f"_{i}"
            used.add(name)
            pd.DataFrame({s.title: [s.text]}).to_excel(xw, sheet_name=name, index=False)
            s.table.to_excel(xw, sheet_name=name, index=False, startrow=3)
            ws = xw.sheets[name]
            ws["A2"].alignment = Alignment(wrap_text=True)
            _style(ws, s.table, 4)
        src = pd.DataFrame([{"Source": v["name"], "Publisher": v.get("publisher"), "URL": v["url"],
                             "Licence": v["licence"]} for v in sources().values()])
        src.to_excel(xw, sheet_name="Sources", index=False)
        _style(xw.sheets["Sources"], src, 1)
        _style(xw.sheets["Cover"], cover, 1)
    return out
