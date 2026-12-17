"""PDF reports with reportlab (pure Python, works on Windows and Linux without system libraries)."""

from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import LongTable, PageBreak, Paragraph, SimpleDocTemplate, Spacer, TableStyle

from bankinsight.reporting.report_data import ReportContent
from bankinsight.utils.configuration import path, sources

BLUE = colors.HexColor("#1F5F8B")


def _styles() -> dict[str, ParagraphStyle]:
    ss = getSampleStyleSheet()
    return {"title": ParagraphStyle("t", parent=ss["Title"], textColor=BLUE, alignment=0, fontSize=20),
            "h2": ParagraphStyle("h2", parent=ss["Heading2"], textColor=BLUE),
            "body": ParagraphStyle("b", parent=ss["BodyText"], fontSize=9, leading=12),
            "small": ParagraphStyle("s", parent=ss["BodyText"], fontSize=7.5, leading=9.5, textColor=colors.HexColor("#5B6770")),
            "cell": ParagraphStyle("c", parent=ss["BodyText"], fontSize=7.5, leading=9)}


def _table(df: pd.DataFrame, width: float, st: dict[str, ParagraphStyle]) -> LongTable:
    data = [[Paragraph(f"<b>{escape(str(c))}</b>", st["cell"]) for c in df.columns]]
    for row in df.itertuples(index=False):
        data.append([Paragraph(escape("" if pd.isna(v) else str(v)), st["cell"]) for v in row])
    t = LongTable(data, colWidths=[width / len(df.columns)] * len(df.columns), repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DCE7F0")),
                           ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#B0BCC6")),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F6F8FA")])]))
    return t


def write_report(rc: ReportContent, out: Path | None = None) -> Path:
    out = out or path("reports") / f"bankinsight_{rc.kind}_report.pdf"
    page = landscape(A4)
    doc = SimpleDocTemplate(str(out), pagesize=page, leftMargin=14 * mm, rightMargin=14 * mm, topMargin=14 * mm,
                            bottomMargin=16 * mm, title=f"BankInsight 360 - {rc.title}", author="BankInsight 360")
    st = _styles()
    width = page[0] - 28 * mm
    story = [Paragraph(escape(rc.title), st["title"]),
             Paragraph(f"Zambia &middot; {escape(rc.period_label)} &middot; generated {escape(rc.generated_utc)} UTC", st["body"]),
             Spacer(1, 6)]
    for n in rc.notes:
        story.append(Paragraph(escape(n), st["small"]))
    for s in rc.sections:
        story += [Spacer(1, 8), Paragraph(escape(s.title), st["h2"])]
        for para in (s.text or "").split("\n"):
            if para.strip():
                story.append(Paragraph(escape(para), st["body"]))
        if s.table is not None and not s.table.empty:
            story += [Spacer(1, 4), _table(s.table, width, st)]
    story += [PageBreak(), Paragraph("Sources", st["h2"])]
    for v in sources().values():
        story.append(Paragraph(f"<b>{escape(v['name'])}</b> - {escape(v.get('publisher', ''))}. {escape(v['url'])}. "
                               f"Licence: {escape(v['licence'])}", st["small"]))

    def footer(canvas, d) -> None:  # noqa: ANN001 - reportlab callback
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.HexColor("#5B6770"))
        canvas.drawString(14 * mm, 8 * mm, "BankInsight 360 - compiled from public sources; not an official BoZ publication")
        canvas.drawRightString(page[0] - 14 * mm, 8 * mm, f"Page {d.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return out
