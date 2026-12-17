"""Bank of Zambia data from the JSON views behind www.boz.zm.

The BoZ website is a single-page application that reads its figures from ``/api/v1/views/<name>``.
These views are not a documented public API: the loader reads them with plain GET requests, keeps the
raw JSON, and fails loudly if the structure changes.

- monetary_policy_rates: one row per Monetary Policy Committee decision (from November 2020).
- overnight_lending_facility_rates: one row per change in the OLF rate.
- boz_zmw_usd_daily_exchange_rates: recent reference fixings (several per day). The last fixing of
  each day is used as that day's value.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pandas as pd

from bankinsight.ingestion.common import OBS_COLUMNS, LoadResult, summarise
from bankinsight.utils.configuration import indicators, path
from bankinsight.utils.file_utils import DownloadError, download
from bankinsight.utils.logging_config import get_logger

log = get_logger("boz")
API = "https://www.boz.zm/api/v1/views/{view}"
PAGED = {"overnight_lending_facility_rates": "?items_per_page=2000&page=0"}
_DT = re.compile(r'datetime="([^"]+)"')


def parse_datetime(field: str) -> pd.Timestamp:
    """BoZ views wrap dates in HTML: ``<time datetime="2026-09-30T12:00:00Z">``."""
    m = _DT.search(field or "")
    if not m:
        raise ValueError(f"No datetime attribute in {field!r}")
    return pd.Timestamp(m.group(1)).tz_convert("Africa/Lusaka")


def parse_view(rows: list[dict[str, Any]], date_field: str, value_field: str, daily_last: bool = False) -> pd.DataFrame:
    if not isinstance(rows, list):
        raise ValueError("BoZ view did not return a list")
    recs = []
    for r in rows:
        if date_field not in r or value_field not in r:
            raise ValueError(f"BoZ view row lacks {date_field}/{value_field}: {sorted(r)}")
        v = str(r[value_field]).strip().replace("%", "")
        if v == "":
            continue
        recs.append({"ts": parse_datetime(r[date_field]), "value": float(v)})
    f = pd.DataFrame(recs, columns=["ts", "value"])
    if f.empty:
        return pd.DataFrame(columns=["period", "value"])
    f = f.sort_values("ts")
    f["period"] = f["ts"].dt.strftime("%Y-%m-%d")
    if daily_last:
        f = f.groupby("period", as_index=False).last()
    else:
        dup = f[f.duplicated("period", keep=False)]
        if not dup.empty and dup.groupby("period")["value"].nunique().gt(1).any():
            raise ValueError(f"Conflicting values on the same date in BoZ view: {dup.to_dict('records')}")
        f = f.drop_duplicates("period", keep="last")
    return f[["period", "value"]].reset_index(drop=True)


_TAG = re.compile(r"<[^>]+>")


def inconsistent_decisions(rows: list[dict[str, Any]], date_field: str, value_field: str,
                           description_field: str = "monetary_policy_rate_description",
                           next_field: str = "next_update") -> dict[str, str]:
    """Dates of records that contradict another record for the SAME meeting (same description).

    Of two conflicting records, the one whose "next update" lies more than six months after its own date is
    treated as the inconsistent one; if that does not single one out, all conflicting records are returned.
    Returns {date (YYYY-MM-DD): reason}. Nothing is corrected - the rows are flagged and excluded.
    """
    recs = []
    for r in rows:
        if description_field not in r:
            return {}
        ts = parse_datetime(r[date_field])
        nxt = pd.to_datetime(str(r.get(next_field, "")).strip(), format="%B %Y", errors="coerce")
        recs.append({"date": ts.strftime("%Y-%m-%d"), "ts": ts.tz_localize(None), "value": str(r[value_field]).strip(),
                     "desc": " ".join(_TAG.sub(" ", r[description_field]).split()), "next": nxt})
    f = pd.DataFrame(recs)
    out: dict[str, str] = {}
    for desc, g in f.groupby("desc"):
        if g["value"].nunique() < 2:
            continue
        odd = g[(g["next"] - g["ts"]).dt.days > 183]
        bad = odd if 0 < len(odd) < len(g) else g
        for r in bad.itertuples():
            others = ", ".join(f"{o.date}: {o.value}%" for o in g.itertuples() if o.date != r.date)
            out[r.date] = (f"source_inconsistent: BoZ lists another record for the same meeting ('{desc}') with a different "
                           f"value ({others}); this record's next-update date ({r.next.strftime('%B %Y') if pd.notna(r.next) else '?'}) "
                           "does not fit the meeting. Excluded, not corrected.")
    return out


def load(force: bool = False, raw_dir: Path | None = None, indicator_ids: list[str] | None = None) -> LoadResult:
    raw_dir = raw_dir or path("raw") / "boz"
    frames, avail, files = [], [], []
    for key, ind in indicators().items():
        if ind["source"] != "boz_api" or (indicator_ids is not None and key not in indicator_ids):
            continue
        sel = ind["selector"]
        url = API.format(view=sel["view"]) + PAGED.get(sel["view"], "")
        dest = raw_dir / f"boz_{sel['view']}.json"
        try:
            info = download(url, dest, force=force, expect="json", view=sel["view"])
        except DownloadError as exc:
            avail.append(summarise(key, ind["source"], pd.DataFrame(columns=OBS_COLUMNS), str(exc)))
            continue
        files.append(info)
        f = parse_view(json.loads(dest.read_text(encoding="utf-8")), sel["date_field"], sel["value_field"],
                       daily_last=ind["frequency"] == "D")
        f["indicator_id"], f["frequency"], f["unit"] = key, ind["frequency"], ind["unit"]
        f["source_id"], f["source_series"], f["note"] = ind["source"], f"boz.zm/api/v1/views/{sel['view']}", ""
        if sel["view"] == "monetary_policy_rates":
            flagged = inconsistent_decisions(json.loads(dest.read_text(encoding="utf-8")), sel["date_field"], sel["value_field"])
            f["note"] = f["period"].map(flagged).fillna("")
            for d, why in flagged.items():
                log.warning("BoZ policy rate %s flagged: %s", d, why)
        frames.append(f[OBS_COLUMNS])
        avail.append(summarise(key, ind["source"], f, f"view {sel['view']}"))
    obs = pd.concat(frames, ignore_index=True) if frames else LoadResult.empty_frame()
    return LoadResult("boz_api", obs, avail, files)
