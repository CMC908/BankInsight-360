"""Data access and shared widgets for the Streamlit pages.

Reads from PostgreSQL when it is configured and loaded, otherwise from data/processed (so the dashboard
also works without a database). The page footer always says which one was used.
"""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from bankinsight.analytics.banking_indicators import Kpi
from bankinsight.utils.configuration import all_indicators, path, sources
from bankinsight.utils.file_utils import read_json
from bankinsight.visualization.financial_tables import format_delta, format_value

OBS_COLS = ["indicator_id", "period", "frequency", "value", "unit", "source_id", "source_series", "note",
            "period_start", "period_end", "quality_flag"]


@st.cache_data(ttl=600, show_spinner="Loading data...")
def load_data() -> tuple[pd.DataFrame, pd.DataFrame, str]:
    """Returns (observations, bank line items, backend description)."""
    try:
        from sqlalchemy import text

        from bankinsight.database import connection

        engine = connection.get_engine()
        st_ = connection.status(engine)
        if st_.get("ok") and st_.get("observations", 0) > 0:
            with engine.connect() as c:
                obs = pd.read_sql(text("""SELECT o.indicator_id, p.label AS period, o.frequency, o.value, o.unit_code AS unit,
                        i.source_id, o.source_series, o.note, p.period_start, p.period_end, o.quality_flag
                        FROM bankinsight.observations o JOIN bankinsight.reporting_periods p USING (period_id)
                        JOIN bankinsight.indicators i USING (indicator_id)"""), c)
                items = pd.read_sql(text("""SELECT b.report_id, b.institution_id AS bank, f.name AS bank_name, b.basis,
                        b.entity, b.period_end::text AS period_end, b.field, b.value, b.unit_code AS unit, b.page,
                        b.evidence, b.source_url, b.verified FROM bankinsight.bank_financials b
                        JOIN bankinsight.financial_institutions f USING (institution_id)"""), c)
            obs["period_start"] = pd.to_datetime(obs["period_start"])
            obs["period_end"] = pd.to_datetime(obs["period_end"])
            obs["frequency"] = obs["frequency"].str.strip()
            return obs[OBS_COLS], items, f"PostgreSQL {st_['server_version']} ({len(obs):,} observations)"
    except Exception:  # noqa: BLE001 - fall back to files
        pass
    p = path("processed")
    if not (p / "observations.parquet").exists():
        return pd.DataFrame(columns=OBS_COLS), pd.DataFrame(), "no data - run scripts/update_data.py"
    obs = pd.read_parquet(p / "observations.parquet")
    items = pd.read_csv(p / "bank_financials.csv")
    return obs[OBS_COLS], items, f"processed files in data/processed ({len(obs):,} observations)"


@st.cache_data(ttl=600)
def load_json(name: str, folder: str = "processed") -> dict[str, Any]:
    f = path(folder) / name
    return read_json(f) if f.exists() else {}


def require_data(obs: pd.DataFrame) -> None:
    if obs.empty:
        st.error("No data has been loaded yet. Run `python scripts/update_data.py` (see START_HERE.md).")
        st.stop()


def kpi_metric(col: Any, k: Kpi | None, help_extra: str = "") -> None:
    if k is None:
        col.metric("n/a", "not available")
        return
    col.metric(k.name if len(k.name) < 42 else k.name[:40] + "...", format_value(k.value, k.unit),
               format_delta(k.delta, k.delta_kind), delta_color="off",
               help=f"{k.name}. Period: {k.period}. Source: {k.source_id}."
                    + (f" Compared with {k.comparison_period}." if k.comparison_period else "") + help_extra)
    col.caption(f"{k.period} · {k.source_id}" + (" · limited" if k.status == "limited" else ""))


def source_footer(indicator_ids: list[str], backend: str | None = None) -> None:
    cat, src = all_indicators(), sources()
    used = []
    for i in indicator_ids:
        s = cat.get(i, {}).get("source")
        if s and s not in used:
            used.append(s)
    lines = []
    for s in used:
        if s == "derived":
            lines.append("**BankInsight 360 calculations** - formulas in docs/methodology.md")
        elif s in src:
            lines.append(f"**{src[s]['name']}** ({src[s].get('publisher', '')}) - {src[s]['url']} - licence: {src[s]['licence']}")
    with st.expander("Sources and notes"):
        for line in lines:
            st.markdown("- " + line)
        lims = [f"**{cat[i]['name']}**: {cat[i]['limitation']}" for i in indicator_ids if cat.get(i, {}).get("limitation")]
        for line in lims:
            st.markdown("- " + " ".join(line.split()))
        if backend:
            st.caption(f"Data read from {backend}.")


def last_update_caption() -> None:
    lu = load_json("last_update.json")
    if lu:
        st.caption(f"Data last updated {lu.get('finished_utc', '?')} UTC · {lu.get('observations_ok', 0):,} usable observations")


def frame_for(obs: pd.DataFrame, ids: list[str]) -> pd.DataFrame:
    cat = all_indicators()
    d = obs[obs["indicator_id"].isin(ids) & (obs["quality_flag"] == "ok")].copy()
    d["indicator"] = d["indicator_id"].map(lambda i: cat.get(i, {}).get("name", i))
    return d.sort_values(["indicator_id", "period_end"])
