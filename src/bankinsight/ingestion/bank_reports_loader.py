"""Bank financial statements (PDF) -> line items with evidence.

For each report in config/bank_reports.yaml the PDF is downloaded unchanged to data/raw/bank_reports/,
its text is extracted page by page in layout mode (pdfplumber), and each rule takes one number from one
line. The output keeps the page number and the full matched line so every figure can be checked against
the document (``scripts/download_data.py --show-bank-evidence`` prints them).

Rules never rescale: values stay in the document's unit (usually K'000).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pandas as pd

from bankinsight.utils.configuration import bank_reports, path
from bankinsight.utils.file_utils import DownloadError, download
from bankinsight.utils.logging_config import get_logger

log = get_logger("bank_reports")

BANK_COLUMNS = ["report_id", "bank", "bank_name", "basis", "entity", "period_end", "field", "value", "unit",
                "page", "evidence", "source_url"]
NUM_COMMA = re.compile(r"\(?-?\d{1,3}(?:,\d{3})+(?:\.\d+)?\)?|\(?-?\d+(?:\.\d+)?\)?%?")
NUM_SPACE = re.compile(r"\(?-?\d{1,3}(?: \d{3})+\)?|\(?-?\d+(?:\.\d+)?\)?%?")


def parse_number(token: str) -> float:
    """'1,234' -> 1234; '(518,315)' -> -518315; '1 834 302' -> 1834302; '53.31%' -> 53.31; '-' -> nan."""
    t = token.strip()
    if t in ("-", "–", ""):
        return float("nan")
    neg = t.startswith("(") and t.endswith(")")
    t = t.strip("()").replace(",", "").replace(" ", "").rstrip("%")
    v = float(t)
    return -v if neg else v


_SPLIT = re.compile(r"(?<![\d,.])(\d{1,2}) (,\d{3}(?:,\d{3})*|\d{1,2}(?:,\d{3})+)(?![\d,])")


def repair_split_numbers(line: str) -> str:
    """Rejoin numbers split by character spacing: '2 2,987,052' -> '22,987,052', '3 ,234,373' -> '3,234,373'.

    Only used for documents that set ``repair_split_numbers: true`` (a note number followed by a value
    would otherwise be merged).
    """
    def join(m: re.Match[str]) -> str:
        merged = m.group(1) + m.group(2)
        return merged if re.fullmatch(r"\d{1,3}(?:,\d{3})+", merged) else m.group(0)

    return _SPLIT.sub(join, line)


def numbers_after(line: str, start: int, space_thousands: bool = False) -> list[float]:
    rx = NUM_SPACE if space_thousands else NUM_COMMA
    return [parse_number(m.group(0)) for m in rx.finditer(line[start:])]


def pdf_lines(pdf: Path) -> list[tuple[int, str]]:
    import pdfplumber

    out = []
    with pdfplumber.open(pdf) as doc:
        for i, page in enumerate(doc.pages, start=1):
            text = page.extract_text(layout=True) or ""
            out.extend((i, ln) for ln in text.splitlines())
    return out


def _rule(spec: Any) -> dict[str, Any]:
    return {"pattern": spec} if isinstance(spec, str) else dict(spec)


def extract_report(report: dict[str, Any], lines: list[tuple[int, str]]) -> tuple[pd.DataFrame, list[str]]:
    """Apply the report's rules. Returns the extracted rows and a list of problems (missing / ambiguous)."""
    rows, problems = [], []
    space = report.get("number_format") == "space_thousands"
    repair = bool(report.get("repair_split_numbers"))
    prepared = [(pg, raw, repair_split_numbers(raw.strip()) if repair else raw.strip()) for pg, raw in lines]
    for field, spec in report["rules"].items():
        rule = _rule(spec)
        rx = re.compile(rule["pattern"], re.I)
        hits = [(pg, ln, m, raw) for pg, raw, ln in prepared for m in [rx.search(ln)] if m]
        hits = [h for h in hits if numbers_after(h[1], h[2].end(), space)]
        if not hits:
            problems.append(f"{report['id']}.{field}: no line matches {rule['pattern']!r}")
            continue
        if len({h[1] for h in hits}) > 1:
            problems.append(f"{report['id']}.{field}: {len(hits)} different lines match; using the first "
                            f"(page {hits[0][0]})")
        pg, ln, m, raw = hits[0]
        nums = numbers_after(ln, m.end(), space)
        periods = report.get("periods_override", {}).get(field, report["periods"])
        for period_end, col in periods.items():
            if col >= len(nums):
                problems.append(f"{report['id']}.{field}: column {col} missing for {period_end}")
                continue
            rows.append({"report_id": report["id"], "bank": report["bank"], "bank_name": report["bank_name"],
                         "basis": report["basis"], "entity": report["entity"], "period_end": period_end,
                         "field": field, "value": nums[col], "unit": rule.get("unit", report["unit"]),
                         "page": pg, "evidence": " ".join(raw.split()), "source_url": report["url"]})
    return pd.DataFrame(rows, columns=BANK_COLUMNS), problems


def load(force: bool = False, raw_dir: Path | None = None) -> tuple[pd.DataFrame, list[dict[str, Any]], list[dict[str, Any]]]:
    """Returns (line items, availability records, file records)."""
    raw_dir = raw_dir or path("raw") / "bank_reports"
    cfg = bank_reports()
    frames, avail, files = [], [], []
    for rep in cfg["reports"]:
        dest = raw_dir / rep["file"]
        try:
            info = download(rep["url"], dest, force=force, expect="pdf", report_id=rep["id"], bank=rep["bank"])
        except DownloadError as exc:
            avail.append({"bank": rep["bank"], "report_id": rep["id"], "status": "unavailable", "detail": str(exc)})
            continue
        files.append(info)
        f, problems = extract_report(rep, pdf_lines(dest))
        for p in problems:
            log.warning(p)
        frames.append(f)
        avail.append({"bank": rep["bank"], "report_id": rep["id"], "basis": rep["basis"],
                      "status": "available" if not f.empty else "unavailable",
                      "fields": sorted(f["field"].unique().tolist()), "detail": "; ".join(problems)})
    for u in cfg.get("unavailable", []):
        avail.append({"bank": u["bank"], "report_id": None, "status": "unavailable", "detail": u["reason"]})
    items = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=BANK_COLUMNS)
    return items, avail, files
