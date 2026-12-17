"""Measure real performance on this machine and write outputs/benchmarks/benchmarks.{json,md}.

Measured: processing of the full dataset, derived-indicator calculation, forecasting backtests, report
generation, PostgreSQL load (COPY vs row-by-row, on the test database) and typical dashboard queries.
Nothing is estimated: every number is a timing from this run (median of several repetitions).
"""

import platform
import statistics
import time

import _bootstrap  # noqa: F401
import pandas as pd

from bankinsight.analytics.financial_ratios import compute_derived
from bankinsight.analytics.forecasting import run_forecast
from bankinsight.processing.transformations import series
from bankinsight.processing.validation import validate
from bankinsight.utils.configuration import path
from bankinsight.utils.file_utils import utc_now, write_json


def timed(fn, repeat: int = 5) -> dict:
    runs = []
    for _ in range(repeat):
        t0 = time.perf_counter()
        fn()
        runs.append(time.perf_counter() - t0)
    return {"median_s": round(statistics.median(runs), 4), "min_s": round(min(runs), 4), "runs": repeat}


def main() -> None:
    obs = pd.read_parquet(path("processed") / "observations.parquet")
    src = obs[obs["source_id"] != "derived"].drop(columns=["quality_flag"])
    res: dict = {"generated_utc": utc_now(), "machine": {"python": platform.python_version(), "system": platform.platform(),
                                                       "processor": platform.processor() or platform.machine()},
                 "dataset": {"observations": len(obs), "indicators": int(obs["indicator_id"].nunique())}, "results": {}}
    r = res["results"]
    r["read_parquet"] = timed(lambda: pd.read_parquet(path("processed") / "observations.parquet"))
    r["validate_all"] = timed(lambda: validate(src))
    valid, _ = validate(src)
    r["derived_indicators"] = timed(lambda: compute_derived(valid))
    s = series(obs, "cpi_inflation_yoy")
    s = s[s.index >= "2013-01-01"]
    r["forecast_backtest_cpi_monthly"] = timed(lambda: run_forecast(s, "cpi_inflation_yoy", "M"), repeat=2)
    q = series(obs, "npl_ratio")
    r["forecast_backtest_npl_quarterly"] = timed(lambda: run_forecast(q, "npl_ratio", "Q"), repeat=3)
    from bankinsight.reporting.generate import generate

    r["report_quarterly_pdf_xlsx_csv"] = timed(lambda: generate("quarterly"), repeat=3)

    try:
        import os
        import sys

        sys.path.insert(0, str(path("processed").parents[1] / "tests"))
        from sqlalchemy import text
        from test_database import _test_url

        from bankinsight.database import connection, queries

        url = os.environ.get("BANKINSIGHT_TEST_DB_URL") or _test_url()
        eng = connection.get_engine(url) if url and "bankinsight_test" in url else None
        if eng is not None and connection.status(eng)["ok"]:
            items = pd.read_csv(path("processed") / "bank_financials.csv")

            def fresh_load():
                connection.drop_schema(eng)
                connection.migrate(eng)
                queries.load_all(eng, obs, items)

            r["db_full_load_copy_with_migrations"] = timed(fresh_load, repeat=3)
            with eng.begin() as c:
                queries.upsert_reference(c)
                pids = queries.upsert_periods(c, obs)
                uid = c.execute(text("INSERT INTO bankinsight.data_updates (status) VALUES ('running') RETURNING update_id")).scalar()
            frame = queries._obs_frame(obs, pids, uid)

            def copy_only():
                raw = eng.raw_connection()
                try:
                    queries.copy_observations(raw.driver_connection, frame)
                    raw.commit()
                finally:
                    raw.close()

            def rowwise():
                with eng.begin() as c:
                    queries.insert_observations_rowwise(c, frame)

            r["db_upsert_copy"] = timed(copy_only, repeat=3) | {"rows": len(frame)}
            r["db_upsert_rowwise_executemany"] = timed(rowwise, repeat=1) | {"rows": len(frame)}
            sql = {"latest_values_view": "SELECT * FROM bankinsight.latest_values",
                   "one_indicator_history": "SELECT * FROM bankinsight.observation_details WHERE indicator_id='odc_private_credit'",
                   "credit_yoy_self_join": open(path("processed").parents[1] / "sql" / "example_queries.sql").read()
                   .split("-- 3.")[1].split("-- 4.")[0].split("\n", 1)[1]}
            for k, q_ in sql.items():
                def run_q(q_=q_):
                    with eng.connect() as c:
                        c.execute(text("SET search_path TO bankinsight, public"))
                        c.execute(text(q_)).fetchall()
                r[f"db_query_{k}"] = timed(run_q, repeat=10)
            connection.drop_schema(eng)
        else:
            res["database_note"] = "test database not reachable; database benchmarks skipped"
    except Exception as exc:  # noqa: BLE001
        res["database_note"] = f"database benchmarks failed: {exc}"

    out = path("benchmarks")
    write_json(out / "benchmarks.json", res)
    lines = ["# BankInsight 360 - measured performance", "", f"Generated {res['generated_utc']} UTC on {res['machine']['system']} "
             f"(Python {res['machine']['python']}). Dataset: {res['dataset']['observations']:,} observations, "
             f"{res['dataset']['indicators']} indicators.", "", "| Operation | Median (s) | Min (s) | Runs |", "|---|---:|---:|---:|"]
    for k, v in r.items():
        lines.append(f"| {k}{' (' + format(v['rows'], ',') + ' rows)' if 'rows' in v else ''} | {v['median_s']} | {v['min_s']} | {v['runs']} |")
    if "database_note" in res:
        lines += ["", res["database_note"]]
    (out / "benchmarks.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
