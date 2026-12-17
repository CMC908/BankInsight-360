"""Create the BankInsight schema in PostgreSQL (applies sql/migrations) and load processed data if present.

Connection settings come from the environment or .env (BANKINSIGHT_DB_URL or PGHOST/PGUSER/PGPASSWORD/PGDATABASE).
"""

import argparse
import json
import sys

import _bootstrap  # noqa: F401
import pandas as pd

from bankinsight.database import connection, queries
from bankinsight.utils.configuration import path
from bankinsight.utils.logging_config import setup_logging

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--reset", action="store_true", help="drop the bankinsight schema first (deletes loaded data)")
    ap.add_argument("--no-load", action="store_true", help="only create the schema")
    a = ap.parse_args()
    setup_logging()
    engine = connection.get_engine()
    if engine is None:
        sys.exit("No database configured. Copy .env.example to .env and set PGHOST/PGUSER/PGPASSWORD/PGDATABASE.")
    st = connection.status(engine)
    if not st["ok"]:
        sys.exit(f"Cannot connect to PostgreSQL: {st['reason']}")
    if a.reset:
        connection.drop_schema(engine)
    applied = connection.migrate(engine)
    print("Migrations applied:", applied or "none (schema up to date)")
    obs_file = path("processed") / "observations.parquet"
    if not a.no_load and obs_file.exists():
        res = queries.load_all(engine, pd.read_parquet(obs_file), pd.read_csv(path("processed") / "bank_financials.csv"))
        print("Loaded:", json.dumps(res))
    print("Table counts:", json.dumps(queries.table_counts(engine)))
