"""File helpers: checksums, provenance sidecars and an HTTP client with retries.

Every downloaded file is kept unchanged in data/raw/<source>/ next to a ``.meta.json`` sidecar that
records the URL, download time, HTTP status, size and SHA-256. Re-running the downloader reuses the
file unless ``force=True``.
"""

from __future__ import annotations

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import requests

from bankinsight.utils.configuration import settings
from bankinsight.utils.logging_config import get_logger

log = get_logger("files")


class DownloadError(RuntimeError):
    """A source could not be downloaded after all retries."""


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def write_json(p: Path, obj: Any) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    tmp.replace(p)


def read_json(p: Path) -> Any:
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def meta_path(p: Path) -> Path:
    return p.with_name(p.name + ".meta.json")


def http_get(url: str, session: requests.Session | None = None, params: dict[str, Any] | None = None,
             sleep: Any = time.sleep) -> requests.Response:
    """GET with retries and exponential backoff on network errors and 429/5xx responses."""
    cfg = settings()["http"]
    s = session or requests.Session()
    if session is None or "python-requests" in str(s.headers.get("User-Agent", "")):
        s.headers["User-Agent"] = cfg["user_agent"]
    last: Exception | None = None
    for attempt in range(cfg["max_retries"] + 1):
        try:
            r = s.get(url, params=params, timeout=cfg["timeout_s"])
            if r.status_code in (429, 500, 502, 503, 504):
                raise requests.HTTPError(f"HTTP {r.status_code}", response=r)
            r.raise_for_status()
            return r
        except (requests.ConnectionError, requests.Timeout, requests.HTTPError) as exc:
            status = getattr(getattr(exc, "response", None), "status_code", None)
            if status is not None and status < 500 and status != 429:
                raise DownloadError(f"{url}: HTTP {status}") from exc
            last = exc
            if attempt < cfg["max_retries"]:
                wait = cfg["backoff_s"] * (2 ** attempt)
                log.warning("Retry %d for %s after %s (waiting %.0fs)", attempt + 1, url, exc, wait)
                sleep(wait)
    raise DownloadError(f"{url}: failed after {cfg['max_retries'] + 1} attempts: {last}")


def download(url: str, dest: Path, force: bool = False, session: requests.Session | None = None,
             expect: str | None = None, **meta: Any) -> dict[str, Any]:
    """Download ``url`` to ``dest`` (unchanged bytes) and write a provenance sidecar.

    ``expect`` ("json", "xml" or "pdf") rejects HTML error pages served with HTTP 200.
    """
    mp = meta_path(dest)
    if dest.exists() and mp.exists() and not force:
        info = read_json(mp)
        info["cached"] = True
        return info
    t0 = time.perf_counter()
    r = http_get(url, session=session)
    body = r.content
    head = body[:400].lstrip().lower()
    if expect == "json" and head[:1] not in (b"{", b"["):
        raise DownloadError(f"{url}: expected JSON, got {head[:60]!r}")
    if expect == "xml" and not head.startswith(b"<?xml") and not head.startswith(b"<"):
        raise DownloadError(f"{url}: expected XML, got {head[:60]!r}")
    if expect == "pdf" and not body.startswith(b"%PDF"):
        raise DownloadError(f"{url}: expected a PDF, got {head[:60]!r}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(body)
    info = {"url": url, "file": dest.name, "downloaded_utc": utc_now(), "http_status": r.status_code,
            "content_type": r.headers.get("Content-Type"), "bytes": len(body), "sha256": sha256_file(dest),
            "seconds": round(time.perf_counter() - t0, 2), **meta}
    write_json(mp, info)
    info["cached"] = False
    log.info("Downloaded %s (%s bytes) -> %s", url, f"{len(body):,}", dest.name)
    return info
