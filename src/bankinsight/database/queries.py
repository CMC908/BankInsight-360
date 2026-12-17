"""Loading data into PostgreSQL and reading it back.

Loading strategy: reference tables (units, sources, indicators, institutions, periods) are upserted;
observations are streamed with COPY into a temporary table and merged with
``INSERT ... ON CONFLICT (indicator_id, period_id) DO UPDATE``. Each load is recorded in data_updates.
A slower row-by-row ``executemany`` path exists only for the benchmark comparison.
"""

from __future__ import annotations

import json
from typing import Any

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine

from bankinsight.utils.configuration import all_indicators, bank_reports, sources, units

S = "bankinsight"


def _sources_rows() -> list[dict[str, Any]]:
    rows = [{"source_id": k, "name": v["name"], "publisher": v.get("publisher"), "url": v["url"],
             "landing_page": v.get("landing_page"), "access_method": v.get("access"), "licence": v["licence"],
             "frequency": v.get("frequency"), "methodology": " ".join(str(v.get("methodology", "")).split()),
             "reliability": v.get("reliability")} for k, v in sources().items()]
    rows.append({"source_id": "derived", "name": "Computed by BankInsight 360", "publisher": "BankInsight 360",
                  "url": "docs/methodology.md", "landing_page": None, "access_method": "calculation",
                  "licence": "Inherits the licences of the input series", "frequency": None,
                  "methodology": "Formulas in config/indicators.yaml (derived) and docs/methodology.md",
                  "reliability": "As reliable as the inputs"})
    return rows


def upsert_reference(conn: Any) -> None:
    for code, u in units().items():
        conn.execute(text(f"INSERT INTO {S}.units (unit_code, label, kind, scale, currency) VALUES (:c,:l,:k,:s,:cur) "
                          "ON CONFLICT (unit_code) DO UPDATE SET label=EXCLUDED.label, kind=EXCLUDED.kind, "
                          "scale=EXCLUDED.scale, currency=EXCLUDED.currency"),
                     {"c": code, "l": u["label"], "k": u["kind"], "s": u["scale"], "cur": u.get("currency")})
    for r in _sources_rows():
        conn.execute(text(f"INSERT INTO {S}.data_sources VALUES (:source_id,:name,:publisher,:url,:landing_page,"
                          ":access_method,:licence,:frequency,:methodology,:reliability) ON CONFLICT (source_id) DO UPDATE "
                          "SET name=EXCLUDED.name, url=EXCLUDED.url, licence=EXCLUDED.licence, "
                          "methodology=EXCLUDED.methodology, reliability=EXCLUDED.reliability"), r)
    for k, i in all_indicators().items():
        conn.execute(text(f"INSERT INTO {S}.indicators VALUES (:id,:name,:cat,:unit,:freq,:src,:status,:der,:desc,:f,:lim) "
                          "ON CONFLICT (indicator_id) DO UPDATE SET name=EXCLUDED.name, category=EXCLUDED.category, "
                          "status=EXCLUDED.status, description=EXCLUDED.description, formula=EXCLUDED.formula, "
                          "limitation=EXCLUDED.limitation"),
                     {"id": k, "name": i["name"], "cat": i["category"], "unit": i["unit"], "freq": i["frequency"],
                      "src": i["source"], "status": i.get("status", "verified"), "der": bool(i["derived"]),
                      "desc": " ".join(str(i.get("description", "")).split()) or None, "f": i.get("formula"),
                      "lim": " ".join(str(i.get("limitation", "")).split()) or None})
    cfg = bank_reports()
    banks = {r["bank"]: (r["bank_name"], r.get("landing_page")) for r in cfg["reports"]}
    banks.update({u["bank"]: (u["bank_name"], None) for u in cfg.get("unavailable", [])})
    for b, (name, site) in banks.items():
        conn.execute(text(f"INSERT INTO {S}.financial_institutions (institution_id, name, website) VALUES (:b,:n,:w) "
                          "ON CONFLICT (institution_id) DO UPDATE SET name=EXCLUDED.name, website=EXCLUDED.website"),
                     {"b": b, "n": name, "w": site})


def upsert_periods(conn: Any, obs: pd.DataFrame) -> dict[tuple[str, str], int]:
    p = obs[["frequency", "period", "period_start", "period_end"]].drop_duplicates(["frequency", "period"])
    conn.execute(text(f"INSERT INTO {S}.reporting_periods (frequency, label, period_start, period_end) "
                      "VALUES (:f,:l,:s,:e) ON CONFLICT (frequency, label) DO NOTHING"),
                 [{"f": r.frequency, "l": r.period, "s": r.period_start.date(), "e": r.period_end.date()}
                  for r in p.itertuples()])
    rows = conn.execute(text(f"SELECT frequency, label, period_id FROM {S}.reporting_periods"))
    return {(f.strip(), lab): pid for f, lab, pid in rows}


def _obs_frame(obs: pd.DataFrame, period_ids: dict[tuple[str, str], int], update_id: int) -> pd.DataFrame:
    f = obs.copy()
    f["period_id"] = [period_ids[(fr, p)] for fr, p in zip(f["frequency"], f["period"], strict=True)]
    f["update_id"] = update_id
    return f[["indicator_id", "unit", "frequency", "period_id", "value", "source_series", "note", "quality_flag",
              "update_id"]].rename(columns={"unit": "unit_code"})


def copy_observations(raw_conn: Any, frame: pd.DataFrame) -> int:
    """COPY rows into a temp table and merge them (psycopg 3 raw connection)."""
    cols = list(frame.columns)
    with raw_conn.cursor() as cur:
        cur.execute(f"CREATE TEMP TABLE tmp_obs (LIKE {S}.observations INCLUDING DEFAULTS) ON COMMIT DROP")
        with cur.copy(f"COPY tmp_obs ({', '.join(cols)}) FROM STDIN") as cp:
            for row in frame.itertuples(index=False):
                cp.write_row([None if (isinstance(v, float) and pd.isna(v)) else v for v in row])
        cur.execute(f"""INSERT INTO {S}.observations ({', '.join(cols)})
                        SELECT {', '.join(cols)} FROM tmp_obs
                        ON CONFLICT (indicator_id, period_id) DO UPDATE SET value = EXCLUDED.value,
                          unit_code = EXCLUDED.unit_code, source_series = EXCLUDED.source_series, note = EXCLUDED.note,
                          quality_flag = EXCLUDED.quality_flag, update_id = EXCLUDED.update_id, loaded_at = now()""")
        return cur.rowcount


def insert_observations_rowwise(conn: Any, frame: pd.DataFrame) -> int:
    """Row-by-row path (benchmark baseline only)."""
    sql = text(f"""INSERT INTO {S}.observations (indicator_id, unit_code, frequency, period_id, value, source_series,
                   note, quality_flag, update_id) VALUES (:indicator_id,:unit_code,:frequency,:period_id,:value,
                   :source_series,:note,:quality_flag,:update_id)
                   ON CONFLICT (indicator_id, period_id) DO UPDATE SET value = EXCLUDED.value""")
    n = 0
    for rec in frame.to_dict("records"):
        conn.execute(sql, rec)
        n += 1
    return n


def load_all(engine: Engine, obs: pd.DataFrame, bank_items: pd.DataFrame) -> dict[str, Any]:
    with engine.begin() as c:
        upsert_reference(c)
        update_id = c.execute(text(f"INSERT INTO {S}.data_updates (status) VALUES ('running') RETURNING update_id")).scalar()
        pids = upsert_periods(c, obs)
    frame = _obs_frame(obs, pids, update_id)
    raw = engine.raw_connection()
    try:
        n = copy_observations(raw.driver_connection, frame)
        raw.commit()
    except Exception:
        raw.rollback()
        with engine.begin() as c:
            c.execute(text(f"UPDATE {S}.data_updates SET status='failed', finished_at=now() WHERE update_id=:u"),
                      {"u": update_id})
        raise
    finally:
        raw.close()
    with engine.begin() as c:
        nb = 0
        for r in bank_items.itertuples():
            c.execute(text(f"""INSERT INTO {S}.bank_financials (institution_id, report_id, basis, entity, period_end, field,
                               value, unit_code, page, evidence, source_url, verified, update_id)
                               VALUES (:b,:rid,:basis,:ent,:pe,:f,:v,:u,:pg,:ev,:url,:ver,:upd)
                               ON CONFLICT (report_id, period_end, field) DO UPDATE SET value=EXCLUDED.value,
                               evidence=EXCLUDED.evidence, verified=EXCLUDED.verified, update_id=EXCLUDED.update_id"""),
                      {"b": r.bank, "rid": r.report_id, "basis": r.basis, "ent": r.entity, "pe": r.period_end,
                       "f": r.field, "v": float(r.value), "u": r.unit, "pg": int(r.page), "ev": r.evidence,
                       "url": r.source_url, "ver": bool(r.verified), "upd": update_id})
            nb += 1
        c.execute(text(f"UPDATE {S}.data_updates SET status='succeeded', finished_at=now(), observations_loaded=:n, "
                       "details=CAST(:d AS jsonb) WHERE update_id=:u"),
                  {"n": n, "d": json.dumps({"bank_items": nb}), "u": update_id})
        c.execute(text(f"ANALYZE {S}.observations"))
    return {"update_id": update_id, "observations_upserted": n, "bank_items": nb}


# ------------------------------------------------------------------------------------------ reads
def read_observations(engine: Engine, indicator_ids: list[str] | None = None, only_ok: bool = True) -> pd.DataFrame:
    where, params = [], {}
    if indicator_ids:
        where.append("indicator_id = ANY(:ids)")
        params["ids"] = indicator_ids
    if only_ok:
        where.append("quality_flag = 'ok'")
    sql = f"SELECT * FROM {S}.observation_details" + (" WHERE " + " AND ".join(where) if where else "") + \
        " ORDER BY indicator_id, period_end"
    with engine.connect() as c:
        return pd.read_sql(text(sql), c, params=params)


def latest_values(engine: Engine) -> pd.DataFrame:
    with engine.connect() as c:
        return pd.read_sql(text(f"SELECT * FROM {S}.latest_values"), c)


def update_history(engine: Engine) -> pd.DataFrame:
    with engine.connect() as c:
        return pd.read_sql(text(f"SELECT * FROM {S}.data_updates ORDER BY update_id DESC"), c)


def table_counts(engine: Engine) -> dict[str, int]:
    out = {}
    with engine.connect() as c:
        for t in ("units", "data_sources", "indicators", "reporting_periods", "financial_institutions",
                  "observations", "bank_financials", "data_updates"):
            out[t] = int(c.execute(text(f"SELECT count(*) FROM {S}.{t}")).scalar())
    return out
