"""IMF data through the SDMX 2.1 REST API (api.imf.org).

One request per dataflow returns every Zambian series (``/data/IMF.STA,<FLOW>/ZMB``). The raw XML is
kept in data/raw/imf/. Each indicator in config/indicators.yaml names the series dimensions it needs;
all other classification dimensions must be totals (``_T``/``_Z``) or absent. If more than one series
with data still matches, the selector is ambiguous and loading stops with an error rather than
guessing.

Unit note: ZMW values (TYPE_OF_TRANSFORMATION = XDC) are delivered in kwacha even though the series
carries ``SCALE = 6``. This was verified against the published % of GDP series (FAS deposits:
225,976,112,779 ZMW = 31.14 % of GDP, implying GDP of about ZMW 726 billion) and is re-checked by
processing.validation on every run.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import pandas as pd

from bankinsight.ingestion.common import OBS_COLUMNS, LoadResult, summarise
from bankinsight.utils.configuration import indicators, path, sources
from bankinsight.utils.file_utils import download
from bankinsight.utils.logging_config import get_logger

log = get_logger("imf")

API = "https://api.imf.org/external/sdmx/2.1/data/IMF.STA,{flow}/ZMB"
CLASSIFICATION_DIMS = ("SECTOR", "COUNTERPARTY_SECTOR", "SEX", "COICOP_1999", "INDEX_TYPE", "ACCOUNTING_ENTRY",
                       "TYPE_OF_TRANSFORMATION")
TOTAL_CODES = ("_T", "_Z")
NON_SELECTOR_KEYS = ("dataflow",)


def parse_sdmx(xml_bytes: bytes) -> list[dict[str, Any]]:
    """Parse an SDMX 2.1 structure-specific data message into a list of series.

    Each series is ``{"key": {dimension/attribute: code}, "obs": [(period, value), ...]}``. Missing
    values ("NaN", empty) are dropped here; they are not observations.
    """
    root = ET.fromstring(xml_bytes)
    out = []
    for s in root.iter():
        if not s.tag.endswith("Series"):
            continue
        obs = []
        for o in s:
            if not o.tag.endswith("Obs"):
                continue
            v = o.get("OBS_VALUE")
            if v in (None, "", "NaN", "NA"):
                continue
            obs.append((o.get("TIME_PERIOD"), float(v)))
        out.append({"key": dict(s.attrib), "obs": obs})
    return out


def select_series(series: list[dict[str, Any]], selector: dict[str, str]) -> dict[str, Any] | None:
    """Return the single series matching ``selector`` (see module docstring)."""
    wanted = {k: v for k, v in selector.items() if k not in NON_SELECTOR_KEYS}
    cands = [s for s in series if s["obs"] and all(s["key"].get(k) == v for k, v in wanted.items())]
    if len(cands) > 1:
        cands = [s for s in cands if all(s["key"].get(d) in (None, *TOTAL_CODES)
                                         for d in CLASSIFICATION_DIMS if d not in wanted)]
    if len(cands) > 1:
        keys = [{k: s["key"].get(k) for k in CLASSIFICATION_DIMS if s["key"].get(k)} for s in cands]
        raise ValueError(f"Ambiguous IMF selector {selector}: {len(cands)} series match: {keys}")
    return cands[0] if cands else None


def series_key(s: dict[str, Any]) -> str:
    keep = ("INDICATOR", "SECTOR", "COUNTERPARTY_SECTOR", "SEX", "COICOP_1999", "INDEX_TYPE",
            "TYPE_OF_TRANSFORMATION", "FREQUENCY")
    return ".".join(f"{k}={s['key'][k]}" for k in keep if s["key"].get(k))


def load(force: bool = False, raw_dir: Path | None = None, indicator_ids: list[str] | None = None) -> LoadResult:
    raw_dir = raw_dir or path("raw") / "imf"
    wanted = {k: v for k, v in indicators().items() if v["source"].startswith("imf_")
              and (indicator_ids is None or k in indicator_ids)}
    flows: dict[str, list[str]] = {}
    for key, ind in wanted.items():
        flows.setdefault(ind["selector"]["dataflow"], []).append(key)
    frames, avail, files = [], [], []
    for flow, keys in flows.items():
        dest = raw_dir / f"imf_{flow.lower()}_zmb.xml"
        info = download(API.format(flow=flow), dest, force=force, expect="xml", dataflow=flow, country="ZMB",
                        source_id=wanted[keys[0]]["source"])
        files.append(info)
        series = parse_sdmx(dest.read_bytes())
        log.info("IMF %s: %d series for Zambia", flow, len(series))
        for key in keys:
            ind = wanted[key]
            s = select_series(series, ind["selector"])
            if s is None:
                avail.append(summarise(key, ind["source"], pd.DataFrame(columns=OBS_COLUMNS),
                                       f"no series with data matches {ind['selector']}"))
                continue
            f = pd.DataFrame(s["obs"], columns=["period", "value"])
            f["indicator_id"], f["frequency"], f["unit"] = key, ind["frequency"], ind["unit"]
            f["source_id"], f["source_series"], f["note"] = ind["source"], f"{flow}:{series_key(s)}", ""
            frames.append(f[OBS_COLUMNS])
            avail.append(summarise(key, ind["source"], f, f"{flow}:{series_key(s)}"))
    obs = pd.concat(frames, ignore_index=True) if frames else LoadResult.empty_frame()
    return LoadResult("imf", obs, avail, files)


def source_ids() -> list[str]:
    return [k for k in sources() if k.startswith("imf_")]
