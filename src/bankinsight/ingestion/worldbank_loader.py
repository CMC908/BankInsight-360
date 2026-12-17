"""World Bank Indicators API v2 (JSON), one request per indicator code.

Indicators with no Zambian observations are recorded as unavailable instead of failing the run.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from bankinsight.ingestion.common import OBS_COLUMNS, LoadResult, summarise
from bankinsight.utils.configuration import indicators, path
from bankinsight.utils.file_utils import DownloadError, download
from bankinsight.utils.logging_config import get_logger

log = get_logger("worldbank")
API = "https://api.worldbank.org/v2/country/ZMB/indicator/{code}?format=json&per_page=200"


def parse_wb(payload: list) -> tuple[pd.DataFrame, dict]:
    """Parse an API response into (period, value) rows plus indicator metadata."""
    if not isinstance(payload, list) or len(payload) < 2 or not payload[1]:
        msg = payload[0].get("message") if isinstance(payload, list) and payload and isinstance(payload[0], dict) else None
        return pd.DataFrame(columns=["period", "value"]), {"message": msg}
    rows = [(r["date"], r["value"]) for r in payload[1] if r.get("value") is not None]
    meta = {"indicator_name": payload[1][0]["indicator"]["value"], "lastupdated": payload[0].get("lastupdated")}
    return pd.DataFrame(rows, columns=["period", "value"]).astype({"value": float}), meta


def load(force: bool = False, raw_dir: Path | None = None, indicator_ids: list[str] | None = None) -> LoadResult:
    raw_dir = raw_dir or path("raw") / "worldbank"
    frames, avail, files = [], [], []
    for key, ind in indicators().items():
        if ind["source"] != "worldbank_wdi" or (indicator_ids is not None and key not in indicator_ids):
            continue
        code = ind["selector"]["code"]
        dest = raw_dir / f"wb_{code}.json"
        try:
            info = download(API.format(code=code), dest, force=force, expect="json", indicator_code=code)
        except DownloadError as exc:
            log.warning("World Bank %s unavailable: %s", code, exc)
            avail.append(summarise(key, ind["source"], pd.DataFrame(columns=OBS_COLUMNS), f"{code}: {exc}"))
            continue
        files.append(info)
        f, meta = parse_wb(json.loads(dest.read_text(encoding="utf-8")))
        if f.empty:
            avail.append(summarise(key, ind["source"], f, f"{code}: {meta.get('message') or 'no Zambian data'}"))
            continue
        f["indicator_id"], f["frequency"], f["unit"] = key, ind["frequency"], ind["unit"]
        f["source_id"], f["source_series"] = ind["source"], f"WDI:{code}"
        f["note"] = f"API lastupdated {meta.get('lastupdated')}"
        frames.append(f[OBS_COLUMNS])
        avail.append(summarise(key, ind["source"], f, f"{code} ({meta.get('indicator_name')})"))
    obs = pd.concat(frames, ignore_index=True) if frames else LoadResult.empty_frame()
    return LoadResult("worldbank_wdi", obs, avail, files)
