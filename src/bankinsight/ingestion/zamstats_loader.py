"""Zambia Statistics Agency monthly inflation releases (WordPress REST API).

ZamStats publishes each month's CPI results as website posts, often partly as images. This loader
reads the text of the posts and extracts only statements of the form
"Annual inflation for <Month> <Year> was recorded at <x> percent" (and the food / non-food
equivalents). Each value keeps the sentence it came from. If two posts state different values for the
same month the month is flagged as conflicting and excluded. Months whose release is image-only are
simply missing - they are never estimated.
"""

from __future__ import annotations

import html
import json
import re
import unicodedata
from pathlib import Path

import pandas as pd

from bankinsight.ingestion.common import OBS_COLUMNS, LoadResult, summarise
from bankinsight.utils.configuration import indicators, path
from bankinsight.utils.file_utils import DownloadError, download
from bankinsight.utils.logging_config import get_logger

log = get_logger("zamstats")
API = "https://www.zamstats.gov.zm/wp-json/wp/v2/posts?search=inflation&per_page=100&page={page}&_fields=id,date,link,title,content"
MONTHS = ("january february march april may june july august september october november december").split()
_M = "(" + "|".join(MONTHS) + ")"
PATTERNS = {
    "headline": re.compile(r"(?:year-on-year|annual) inflation(?: rate)? for " + _M + r" (\d{4})\b([^\d]{0,45}?)(\d{1,2}(?:\.\d)?)\s*(?:percent|%)", re.I),
    "food": re.compile(r"annual food inflation(?: rate)? for " + _M + r" (\d{4})\b([^\d]{0,45}?)(\d{1,2}(?:\.\d)?)\s*(?:percent|%)", re.I),
    "nonfood": re.compile(r"annual non-food inflation(?: rate)? for " + _M + r" (\d{4})\b([^\d]{0,45}?)(\d{1,2}(?:\.\d)?)\s*(?:percent|%)", re.I),
}
_ALLOWED_VERBS = re.compile(r"^(?:\s|was|recorded|at|is|remains|remained|stood|increased|rose|slowed|down|to|dropped|"
                            r"declined|decreased|eased|has|been|of)*$", re.I)


def clean_text(raw_html: str) -> str:
    """Strip tags, normalise Unicode (posts use bold math letters) and repair split numbers ("1 6.5", "202 6")."""
    t = unicodedata.normalize("NFKC", html.unescape(re.sub(r"<[^>]+>", " ", raw_html)))
    t = " ".join(t.split())
    t = re.sub(r"(?<=\d) (?=\d)", "", t)
    t = re.sub(r"(?<=\d) ?\. ?(?=\d)", ".", t)
    return t


def extract(posts: list[dict]) -> pd.DataFrame:
    """All (kind, period, value, sentence, post) statements found in the posts."""
    rows = []
    for p in posts:
        text = clean_text(p.get("content", {}).get("rendered", ""))
        for kind, rx in PATTERNS.items():
            for m in rx.finditer(text):
                month, year, middle, val = m.groups()
                if not _ALLOWED_VERBS.match(middle):
                    continue
                period = f"{year}-{MONTHS.index(month.lower()) + 1:02d}"
                start = max(0, m.start() - 20)
                rows.append({"kind": kind, "period": period, "value": float(val),
                             "evidence": text[start:m.end() + 30], "post": p.get("link"), "post_date": p.get("date")})
    return pd.DataFrame(rows, columns=["kind", "period", "value", "evidence", "post", "post_date"])


def resolve(statements: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """One value per (kind, period); periods with conflicting statements are returned separately."""
    if statements.empty:
        return statements, statements
    g = statements.groupby(["kind", "period"])["value"].nunique()
    bad = g[g > 1].index
    is_bad = statements.set_index(["kind", "period"]).index.isin(bad)
    ok = statements[~is_bad].sort_values("post_date").groupby(["kind", "period"], as_index=False).first()
    return ok, statements[is_bad]


def load(force: bool = False, raw_dir: Path | None = None, indicator_ids: list[str] | None = None) -> LoadResult:
    raw_dir = raw_dir or path("raw") / "zamstats"
    wanted = {k: v for k, v in indicators().items() if v["source"] == "zamstats_web"
              and (indicator_ids is None or k in indicator_ids)}
    posts, files = [], []
    for page in (1, 2, 3):
        dest = raw_dir / f"zamstats_inflation_posts_p{page}.json"
        try:
            info = download(API.format(page=page), dest, force=force, expect="json", page=page)
        except DownloadError as exc:
            if page == 1:
                raise
            log.info("ZamStats page %d not available (%s); stopping", page, exc)
            break
        files.append(info)
        batch = json.loads(dest.read_text(encoding="utf-8"))
        posts.extend(batch)
        if len(batch) < 100:
            break
    statements = extract(posts)
    ok, conflicts = resolve(statements)
    statements.to_csv(raw_dir / "zamstats_extracted_statements.csv", index=False)
    frames, avail = [], []
    for key, ind in wanted.items():
        f = ok[ok["kind"] == ind["selector"]["kind"]].copy()
        f["indicator_id"], f["frequency"], f["unit"] = key, ind["frequency"], ind["unit"]
        f["source_id"], f["source_series"] = ind["source"], f["post"]
        f["note"] = f["evidence"].str.slice(0, 240)
        frames.append(f[OBS_COLUMNS])
        n_conf = conflicts[conflicts["kind"] == ind["selector"]["kind"]]["period"].nunique() if not conflicts.empty else 0
        avail.append(summarise(key, ind["source"], f, f"{len(posts)} posts read; {n_conf} conflicting months excluded"))
    obs = pd.concat(frames, ignore_index=True) if frames else LoadResult.empty_frame()
    log.info("ZamStats: %d posts, %d statements, %d conflicting", len(posts), len(statements), len(conflicts))
    return LoadResult("zamstats_web", obs, avail, files)
