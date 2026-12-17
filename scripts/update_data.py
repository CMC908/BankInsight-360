"""Full update: download (cached unless --force), process, validate, load PostgreSQL, forecasts, reports."""

import argparse
import json

import _bootstrap  # noqa: F401

from bankinsight.analytics.run_forecasts import run_all
from bankinsight.pipeline import run
from bankinsight.reporting.availability_report import write as write_availability
from bankinsight.reporting.generate import generate_all

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--force", action="store_true", help="re-download all source files")
    ap.add_argument("--no-db", action="store_true", help="skip the PostgreSQL load")
    ap.add_argument("--skip-reports", action="store_true")
    a = ap.parse_args()
    summary = run(force_download=a.force, load_db=not a.no_db)
    summary["availability_report"] = str(write_availability().name)
    fc = run_all()
    summary["forecasts"] = [{k: r[k] for k in ("id", "chosen_model", "beats_baseline")} for r in fc["results"]]
    if not a.skip_reports:
        summary["reports"] = [str(p.name) for p in generate_all()]
    print(json.dumps(summary, indent=2, default=str))
