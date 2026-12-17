"""Configuration loading and project paths.

All paths are resolved relative to the project root, so the project can be moved to another
computer. The database connection comes only from environment variables (or a local .env file).
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[3]
CONFIG_DIR = PROJECT_ROOT / "config"


def _load_dotenv() -> None:
    env = PROJECT_ROOT / ".env"
    if not env.exists():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()


def read_yaml(name: str) -> dict[str, Any]:
    with open(CONFIG_DIR / name, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


@lru_cache(maxsize=1)
def settings() -> dict[str, Any]:
    return read_yaml("settings.yaml")


@lru_cache(maxsize=1)
def sources() -> dict[str, dict[str, Any]]:
    return read_yaml("sources.yaml")["sources"]


@lru_cache(maxsize=1)
def indicator_catalogue() -> dict[str, Any]:
    return read_yaml("indicators.yaml")


def indicators() -> dict[str, dict[str, Any]]:
    """Source indicators (downloaded series)."""
    return indicator_catalogue()["indicators"]


def derived_indicators() -> dict[str, dict[str, Any]]:
    return indicator_catalogue().get("derived", {})


def all_indicators() -> dict[str, dict[str, Any]]:
    """Source and derived indicators with a common set of fields."""
    out: dict[str, dict[str, Any]] = {}
    for key, ind in indicators().items():
        out[key] = {**ind, "id": key, "derived": False}
    for key, ind in derived_indicators().items():
        out[key] = {**ind, "id": key, "derived": True, "source": "derived", "status": ind.get("status", "verified")}
    return out


@lru_cache(maxsize=1)
def bank_reports() -> dict[str, Any]:
    return read_yaml("bank_reports.yaml")


def units() -> dict[str, dict[str, Any]]:
    return settings()["units"]


def path(key: str) -> Path:
    """Project path from settings.paths, created on demand."""
    p = PROJECT_ROOT / settings()["paths"][key]
    p.mkdir(parents=True, exist_ok=True)
    return p


def database_url() -> str | None:
    """SQLAlchemy URL from the environment. Returns None when no database is configured.

    Order: BANKINSIGHT_DB_URL, then the standard libpq variables PGHOST/PGPORT/PGUSER/PGPASSWORD/PGDATABASE.
    Passwords are never stored in the project files.
    """
    url = os.environ.get("BANKINSIGHT_DB_URL")
    if url:
        return url
    host = os.environ.get("PGHOST")
    if not host:
        return None
    from urllib.parse import quote_plus

    user = os.environ.get("PGUSER", "")
    pwd = os.environ.get("PGPASSWORD", "")
    port = os.environ.get("PGPORT", "5432")
    db = os.environ.get("PGDATABASE", settings()["database"]["default_database"])
    auth = quote_plus(user) + (":" + quote_plus(pwd) if pwd else "") + ("@" if user else "")
    if host.startswith("/"):  # unix socket directory
        return f"postgresql+psycopg://{auth}/{db}?host={quote_plus(host)}&port={port}"
    return f"postgresql+psycopg://{auth}{host}:{port}/{db}"
