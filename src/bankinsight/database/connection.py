"""PostgreSQL connection and migrations.

The connection string comes only from the environment (BANKINSIGHT_DB_URL, or PGHOST/PGPORT/PGUSER/
PGPASSWORD/PGDATABASE, optionally from a local .env). Migrations are the numbered files in
sql/migrations/, applied once each and recorded in bankinsight.schema_migrations.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from bankinsight.utils.configuration import PROJECT_ROOT, database_url
from bankinsight.utils.logging_config import get_logger

log = get_logger("db")
MIGRATIONS = PROJECT_ROOT / "sql" / "migrations"
SCHEMA = "bankinsight"


def get_engine(url: str | None = None) -> Engine | None:
    url = url or database_url()
    if not url:
        return None
    return create_engine(url, pool_pre_ping=True, future=True)


def status(engine: Engine | None) -> dict[str, Any]:
    """Connection check for the dashboard and verify_installation (never raises)."""
    if engine is None:
        return {"ok": False, "reason": "no database configured"}
    try:
        with engine.connect() as c:
            ver = c.execute(text("SHOW server_version")).scalar()
            has = c.execute(text("SELECT to_regclass('bankinsight.observations') IS NOT NULL")).scalar()
            n = c.execute(text("SELECT count(*) FROM bankinsight.observations")).scalar() if has else 0
        return {"ok": True, "server_version": ver, "schema_ready": bool(has), "observations": int(n or 0)}
    except Exception as exc:  # noqa: BLE001 - reported to the user, not raised
        return {"ok": False, "reason": f"{type(exc).__name__}: {str(exc).splitlines()[0][:200]}"}


def migration_files() -> list[Path]:
    return sorted(MIGRATIONS.glob("[0-9][0-9][0-9][0-9]_*.sql"))


def migrate(engine: Engine) -> list[str]:
    """Apply pending migrations in order inside one transaction each. Returns the versions applied."""
    applied: list[str] = []
    with engine.begin() as c:
        c.execute(text(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}"))
        c.execute(text(f"CREATE TABLE IF NOT EXISTS {SCHEMA}.schema_migrations "
                       "(version text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())"))
        done = {r[0] for r in c.execute(text(f"SELECT version FROM {SCHEMA}.schema_migrations"))}
    for f in migration_files():
        version = f.stem
        if version in done:
            continue
        sql = f.read_text(encoding="utf-8")
        raw = engine.raw_connection()
        try:
            with raw.cursor() as cur:
                cur.execute(sql)
                cur.execute(f"INSERT INTO {SCHEMA}.schema_migrations (version) VALUES (%s)", (version,))
            raw.commit()
        except Exception:
            raw.rollback()
            raise
        finally:
            raw.close()
        applied.append(version)
        log.info("Applied migration %s", version)
    return applied


def drop_schema(engine: Engine) -> None:
    """Remove all BankInsight tables (used by tests on a separate test database and by --reset)."""
    with engine.begin() as c:
        c.execute(text(f"DROP SCHEMA IF EXISTS {SCHEMA} CASCADE"))
