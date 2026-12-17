"""Database schema, constraints and loading, run against a SEPARATE test database.

Set BANKINSIGHT_TEST_DB_URL (e.g. postgresql+psycopg:///bankinsight_test?host=/tmp) or PGHOST with a
database called bankinsight_test. Tests are skipped when no test database is reachable. All rows written
here are SYNTHETIC and the schema is dropped afterwards.
"""

import os

import pandas as pd
import pytest
from conftest import make_obs
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from bankinsight.database import connection, queries
from bankinsight.processing.cleaning import clean_observations


def _test_url():
    url = os.environ.get("BANKINSIGHT_TEST_DB_URL")
    if url:
        return url
    from bankinsight.utils.configuration import database_url

    base = database_url()
    if not base:
        return None
    # same server, test database (never the main database)
    db = os.environ.get("PGDATABASE", "bankinsight")
    return base.replace(f"/{db}", "/bankinsight_test", 1) if f"/{db}" in base else None


@pytest.fixture(scope="module")
def engine():
    url = _test_url()
    if not url or "bankinsight_test" not in url:
        pytest.skip("no test database configured")
    eng = connection.get_engine(url)
    if not connection.status(eng)["ok"]:
        pytest.skip("test database not reachable")
    connection.drop_schema(eng)
    applied = connection.migrate(eng)
    assert applied == [f.stem for f in connection.migration_files()]
    yield eng
    connection.drop_schema(eng)
    eng.dispose()


def _synthetic_obs():
    o = clean_observations(pd.concat([
        make_obs("cpi_inflation_yoy", "PCT", "M", ["2024-01", "2024-02"], [10.0, 11.0]),
        make_obs("fsi_total_assets", "ZMW", "Q", ["2024-Q1"], [1e9]),
    ], ignore_index=True))
    o["quality_flag"] = "ok"
    o["source_id"] = "imf_cpi"
    return o


def test_migrations_are_idempotent(engine):
    assert connection.migrate(engine) == []


def test_load_and_upsert(engine):
    items = pd.DataFrame([{"report_id": "synthetic", "bank": "absa", "basis": "boz_s92_regulatory", "entity": "bank",
                           "period_end": "2024-12-31", "field": "total_assets", "value": 1.0, "unit": "ZMW_TH", "page": 1,
                           "evidence": "SYNTHETIC", "source_url": "file://synthetic", "verified": False}])
    r1 = queries.load_all(engine, _synthetic_obs(), items)
    assert r1["observations_upserted"] == 3
    o2 = _synthetic_obs()
    o2.loc[0, "value"] = 99.0
    queries.load_all(engine, o2, items)
    counts = queries.table_counts(engine)
    assert counts["observations"] == 3  # upsert, not duplicate
    df = queries.read_observations(engine, ["cpi_inflation_yoy"])
    assert df.sort_values("period_end")["value"].iloc[0] == 99.0
    assert len(queries.update_history(engine)) == 2


def test_unit_constraint_blocks_wrong_unit(engine):
    with engine.begin() as c:
        pid = c.execute(text("SELECT period_id FROM bankinsight.reporting_periods WHERE frequency='M' LIMIT 1")).scalar()
    with pytest.raises(IntegrityError):
        with engine.begin() as c:
            c.execute(text("INSERT INTO bankinsight.observations (indicator_id, unit_code, frequency, period_id, value) "
                           "VALUES ('cpi_inflation_yoy', 'ZMW', 'M', :p, 1)"), {"p": pid})


def test_frequency_constraint_blocks_wrong_period(engine):
    with engine.begin() as c:
        pid = c.execute(text("SELECT period_id FROM bankinsight.reporting_periods WHERE frequency='Q' LIMIT 1")).scalar()
    with pytest.raises(IntegrityError):
        with engine.begin() as c:
            c.execute(text("INSERT INTO bankinsight.observations (indicator_id, unit_code, frequency, period_id, value) "
                           "VALUES ('cpi_inflation_yoy', 'PCT', 'M', :p, 1)"), {"p": pid})


def test_views(engine):
    lv = queries.latest_values(engine)
    assert set(lv["indicator_id"]) >= {"cpi_inflation_yoy"}
    with engine.connect() as c:
        n = c.execute(text("SELECT count(*) FROM bankinsight.inflation_statistics")).scalar()
    assert n == 2
