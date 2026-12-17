"""End-to-end data update: download -> clean -> standardise -> validate -> derive -> save -> (database).

Outputs (data/processed/):
  observations.parquet / .csv   all observations (source and derived) with quality_flag
  indicators.csv                indicator catalogue with coverage
  bank_financials.csv           bank line items with evidence lines
  availability.json             what each source returned (feeds docs/data_availability_report.md)
  validation_issues.csv         every validation finding
  cross_checks.json             results of the cross-source checks
  provenance.json               every raw file with URL, download time and SHA-256
"""

from __future__ import annotations

import json
import time
from typing import Any

import pandas as pd

from bankinsight.analytics.financial_ratios import compute_derived
from bankinsight.ingestion import bank_reports_loader, boz_loader, imf_loader, worldbank_loader, zamstats_loader
from bankinsight.processing.cleaning import clean_observations
from bankinsight.processing.standardization import rebase_old_kwacha_fx
from bankinsight.processing.validation import cross_checks, validate
from bankinsight.utils.configuration import PROJECT_ROOT, all_indicators, path, sources
from bankinsight.utils.file_utils import utc_now, write_json
from bankinsight.utils.logging_config import get_logger, setup_logging

log = get_logger("pipeline")
LOADERS = {"imf": imf_loader, "worldbank": worldbank_loader, "boz": boz_loader, "zamstats": zamstats_loader}


def verify_bank_items(items: pd.DataFrame) -> pd.DataFrame:
    """Compare extracted bank figures with the manually checked values in data/external."""
    ref = pd.read_csv(path("external") / "bank_report_verification.csv")
    m = items.merge(ref, on=["report_id", "period_end", "field"], how="left")
    m["verified"] = (m["expected_value"] - m["value"]).abs() < 1e-6
    m["verification"] = m.apply(lambda r: "matches manual check" if r["verified"] else
                                ("no manual check recorded" if pd.isna(r["expected_value"])
                                 else f"MISMATCH: expected {r['expected_value']}"), axis=1)
    return m.drop(columns=["expected_value", "unit_y"], errors="ignore").rename(columns={"unit_x": "unit"})


def run(force_download: bool = False, load_db: bool = True, timings: dict[str, float] | None = None) -> dict[str, Any]:
    setup_logging()
    t_all = time.perf_counter()
    timings = timings if timings is not None else {}
    raw_frames, availability, files = [], [], []
    for name, loader in LOADERS.items():
        t0 = time.perf_counter()
        res = loader.load(force=force_download)
        timings[f"load_{name}"] = round(time.perf_counter() - t0, 3)
        raw_frames.append(res.observations)
        availability += res.availability
        files += res.files
    raw = pd.concat(raw_frames, ignore_index=True)
    log.info("Loaded %d raw observations for %d indicators", len(raw), raw["indicator_id"].nunique())

    t0 = time.perf_counter()
    obs = clean_observations(raw)
    obs, n_rebased = rebase_old_kwacha_fx(obs)
    obs, issues = validate(obs)
    derived = compute_derived(obs)
    obs = pd.concat([obs, derived], ignore_index=True)
    checks = cross_checks(obs)
    timings["process"] = round(time.perf_counter() - t0, 3)

    t0 = time.perf_counter()
    items, bank_avail, bank_files = bank_reports_loader.load(force=force_download)
    items = verify_bank_items(items)
    files += bank_files
    timings["bank_reports"] = round(time.perf_counter() - t0, 3)

    t0 = time.perf_counter()
    out = path("processed")
    obs = obs.sort_values(["indicator_id", "period_end"]).reset_index(drop=True)
    obs.to_parquet(out / "observations.parquet", index=False)
    obs.to_csv(out / "observations.csv", index=False)
    items.to_csv(out / "bank_financials.csv", index=False)
    issues.to_csv(out / "validation_issues.csv", index=False)
    cat = pd.DataFrame(all_indicators().values())
    ok = obs[obs["quality_flag"] == "ok"].groupby("indicator_id").agg(
        observations=("value", "size"), first_period=("period", "first"), last_period=("period", "last"))
    cat = cat.merge(ok, left_on="id", right_index=True, how="left")
    cat.drop(columns=["selector", "group"], errors="ignore").to_csv(out / "indicators.csv", index=False)
    write_json(out / "availability.json", {"generated_utc": utc_now(), "indicators": availability, "banks": bank_avail})
    write_json(out / "cross_checks.json", {"generated_utc": utc_now(), "checks": checks})
    write_json(out / "provenance.json", {"generated_utc": utc_now(), "sources": sources(),
                                         "files": [{**f, "path": f"data/raw/.../{f.get('file')}"} for f in files]})
    timings["save"] = round(time.perf_counter() - t0, 3)

    db_result: dict[str, Any] = {"loaded": False}
    if load_db:
        from bankinsight.database import connection, queries

        engine = connection.get_engine()
        if engine is None:
            db_result["reason"] = "no database configured (set BANKINSIGHT_DB_URL or PGHOST)"
        else:
            t0 = time.perf_counter()
            connection.migrate(engine)
            db_result = queries.load_all(engine, obs, items)
            timings["database_load"] = round(time.perf_counter() - t0, 3)
            db_result["loaded"] = True
    timings["total"] = round(time.perf_counter() - t_all, 3)
    summary = {
        "finished_utc": utc_now(), "observations": int(len(obs)),
        "observations_ok": int((obs["quality_flag"] == "ok").sum()),
        "indicators_with_data": int(obs.loc[obs["quality_flag"] == "ok", "indicator_id"].nunique()),
        "unavailable_indicators": [a["indicator_id"] for a in availability if a["status"] != "available"],
        "rebased_fx_rows": n_rebased, "issues": issues["severity"].value_counts().to_dict(),
        "cross_checks": [{k: c[k] for k in ("check", "compared", "within_tolerance", "max_abs_difference", "passed", "outside_tolerance")} for c in checks],
        "bank_items": int(len(items)), "bank_items_verified": int(items["verified"].sum()),
        "database": db_result, "timings_s": timings,
    }
    hist = path("logs") / "update_history.jsonl"
    with open(hist, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(summary, default=str) + "\n")
    write_json(out / "last_update.json", summary)
    log.info("Update finished: %s", json.dumps({k: summary[k] for k in ("observations", "indicators_with_data", "issues")}))
    return summary


if __name__ == "__main__":
    print(json.dumps(run(load_db=False), indent=2, default=str))
    print(PROJECT_ROOT)
