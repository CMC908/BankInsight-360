"""Write docs/data_availability_report.md from what the last update actually retrieved.

Classification:
- VERIFIED: retrieved from an official source, catalogue status "verified", passes validation.
- LIMITED: retrieved, but with a documented limitation (short history, non-API source, scraped text,
  partial coverage) - shown with a warning.
- UNAVAILABLE: requested but not obtainable in this update (source has no data, API failure, no
  machine-readable publication) or excluded as implausible. Never replaced with estimates.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from bankinsight.utils.configuration import PROJECT_ROOT, all_indicators, bank_reports, path, sources
from bankinsight.utils.file_utils import read_json

# Spec items for which no public machine-readable Zambian source exists (checked 2026-12-17).
NOT_PUBLISHED = [
    ("Provincial / district banking, credit or inclusion data", "Not published in machine-readable form by BoZ or ZamStats; "
     "FinScope Zambia survey reports give some provincial figures only as PDF tables for survey years. Not used, not estimated."),
    ("Individual-bank NPL ratios, capital ratios and liquidity for all banks", "Only in each bank's own s.92 statement PDF; "
     "collected for the banks listed under Bank statements below."),
    ("Monthly mobile-money / payment-system volumes by provider", "BoZ publishes National Payment Systems statistics as "
     "periodic PDF/press material; annual totals are taken from the IMF FAS instead."),
    ("Interbank rate history", "BoZ website view for the overnight interbank rate returned no rows on 2026-12-17."),
    ("BoZ inflation table", "BoZ inflation view returned no rows; ZamStats releases and the IMF CPI dataset are used."),
    ("Lending-rate series after June 2021", "IMF MFS_IR ends in 2021-06; the series is also excluded as implausible "
     "(8.5% in 2021 vs a World Bank 2020 value of 9.5% and a policy rate around 8-9%)."),
    ("ZamStats provincial inflation", "Published inside release text and images without a consistent machine-readable "
     "month/value structure; not parsed."),
]


def classify(row: dict, cat: dict) -> str:
    if row["status"] != "available":
        return "UNAVAILABLE"
    st = cat.get(row["indicator_id"], {}).get("status", "verified")
    return {"verified": "VERIFIED", "limited": "LIMITED", "excluded": "UNAVAILABLE"}[st]


def build() -> str:
    cat, src = all_indicators(), sources()
    av = read_json(path("processed") / "availability.json")
    checks = read_json(path("processed") / "cross_checks.json").get("checks", [])
    lu = read_json(path("processed") / "last_update.json")
    rows = []
    for r in av["indicators"]:
        c = cat.get(r["indicator_id"], {})
        cls = classify(r, cat)
        reason = r.get("detail", "") if cls == "UNAVAILABLE" and r["status"] != "available" else \
            " ".join(str(c.get("limitation", "")).split())
        rows.append({"Class": cls, "Indicator": c.get("name", r["indicator_id"]), "ID": r["indicator_id"],
                     "Source": src.get(r["source_id"], {}).get("name", r["source_id"]).split(" (")[0],
                     "Freq": c.get("frequency", ""), "Unit": c.get("unit", ""), "Obs": r.get("observations", 0),
                     "Coverage": f"{r.get('first_period') or ''} - {r.get('last_period') or ''}" if r.get("observations") else "",
                     "Notes": reason})
    df = pd.DataFrame(rows)
    order = {"VERIFIED": 0, "LIMITED": 1, "UNAVAILABLE": 2}
    df = df.sort_values(["Class", "Source", "ID"], key=lambda s: s.map(order) if s.name == "Class" else s)
    counts = df["Class"].value_counts().to_dict()
    derived = {k: v for k, v in cat.items() if v.get("derived")}

    def md(t: pd.DataFrame) -> str:
        cols = list(t.columns)
        out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
        for r in t.itertuples(index=False):
            out.append("| " + " | ".join(str(v).replace("|", "/").replace("\n", " ") for v in r) + " |")
        return "\n".join(out)

    L = ["# Data availability report", "",
         f"Generated automatically by `bankinsight.reporting.availability_report` from the update finished "
         f"{lu.get('finished_utc', '?')} UTC. Sources were probed and checked on 2026-12-17.", "",
         "BankInsight 360 uses only data that could be retrieved from official or primary public sources. Nothing in the "
         "dashboards is estimated, interpolated or invented. Each requested indicator is classified as:", "",
         "- **VERIFIED** - retrieved from an official source and passes validation.",
         "- **LIMITED** - retrieved, but with a limitation stated in the Notes column and on the dashboard.",
         "- **UNAVAILABLE** - not obtainable (or excluded as implausible). It is shown as missing, never filled.", "",
         f"**Summary:** {counts.get('VERIFIED', 0)} verified, {counts.get('LIMITED', 0)} limited, "
         f"{counts.get('UNAVAILABLE', 0)} unavailable source indicators; {len(derived)} derived indicators computed from "
         f"verified inputs; {lu.get('observations_ok', 0):,} usable observations.", "",
         "## Source indicators", "", md(df), "",
         "## Derived indicators", "",
         "Computed by BankInsight 360 only for periods where every input is observed (see docs/methodology.md).", "",
         md(pd.DataFrame([{"ID": k, "Indicator": v["name"], "Formula": v.get("formula", ""), "Freq": v["frequency"]}
                          for k, v in derived.items()])), "",
         "## Cross-source checks", "",
         md(pd.DataFrame([{"Check": c["check"], "Compared": c["compared"], "Within tolerance": c.get("within_tolerance"),
                           "Max difference": c["max_abs_difference"], "Tolerance": f"{c['tolerance']} {c['unit']}",
                           "Passed": "yes" if c["passed"] else "no",
                           "Outside tolerance": ", ".join(f"{k}: {v}" for k, v in c.get("outside_tolerance", {}).items()) or "-",
                           "Note": c["detail"]} for c in checks])), "",
         "## Bank statements", ""]
    bank_rows = []
    for b in av.get("banks", []):
        bank_rows.append({"Bank": b["bank"], "Report": b.get("report_id") or "-", "Basis": b.get("basis", "-"),
                          "Status": b["status"], "Fields": ", ".join(b.get("fields", [])) or "-", "Notes": b.get("detail") or "-"})
    L += [md(pd.DataFrame(bank_rows)), "",
          "Every extracted figure is compared with a manually checked value in `data/external/bank_report_verification.csv` "
          f"({lu.get('bank_items_verified', 0)} of {lu.get('bank_items', 0)} items matched in the last update). "
          "Statements use different bases (BoZ s.92 regulatory statements, abridged audited IFRS results, an IFRS annual "
          "report), so the dashboard compares ratios with warnings rather than ranking banks.", "",
          "Report URLs:", ""]
    L += [f"- {r['bank_name']}: {r['url']}" for r in bank_reports()["reports"]]
    L += ["", "## Requested data with no public machine-readable source", "",
          md(pd.DataFrame(NOT_PUBLISHED, columns=["Data", "Finding"])), "",
          "## What this means for users", "",
          "- Headline banking-sector figures are national aggregates for all deposit takers; they cannot be split by bank, "
          "province or product from public data.",
          "- The latest period differs by indicator (monthly series end around two months before today, quarterly FSI "
          "data about one quarter later, annual FAS/WDI data up to a year later). Every chart and KPI states its period.",
          "- World Bank API requests sometimes fail (HTTP 502 / timeouts). Failed indicators are listed as UNAVAILABLE "
          "for that update; running `python scripts/update_data.py` again retries them.", ""]
    return "\n".join(L)


def write(dest: Path | None = None) -> Path:
    dest = dest or PROJECT_ROOT / "docs" / "data_availability_report.md"
    dest.write_text(build(), encoding="utf-8")
    return dest


if __name__ == "__main__":
    print(write())
