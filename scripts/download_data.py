"""Download all raw data (cached; --force re-downloads). Does not touch the database."""

import argparse
import json

import _bootstrap  # noqa: F401

from bankinsight.ingestion import bank_reports_loader, boz_loader, imf_loader, worldbank_loader, zamstats_loader
from bankinsight.utils.logging_config import setup_logging

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--force", action="store_true", help="re-download files that are already cached")
    a = ap.parse_args()
    setup_logging()
    report = {}
    for name, mod in [("imf", imf_loader), ("worldbank", worldbank_loader), ("boz", boz_loader), ("zamstats", zamstats_loader)]:
        r = mod.load(force=a.force)
        report[name] = {"observations": len(r.observations),
                        "unavailable": [x["indicator_id"] for x in r.availability if x["status"] != "available"]}
    items, avail, _ = bank_reports_loader.load(force=a.force)
    report["bank_reports"] = {"items": len(items), "unavailable": [x["bank"] for x in avail if x["status"] != "available"]}
    print(json.dumps(report, indent=2))
