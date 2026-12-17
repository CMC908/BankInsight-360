"""Cleaning: period labels, dates and numeric values.

Sources label periods differently (2025, 2025-Q4, 2026-M10, 2024-12, 2026-09-30). Every observation
gets one standard label and explicit start/end dates so periods of different frequencies are never
confused.
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

_Q = re.compile(r"^(\d{4})-?Q([1-4])$")
_M = re.compile(r"^(\d{4})-M?(\d{1,2})$")
_A = re.compile(r"^(\d{4})(?:-A)?$")
_D = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")


class PeriodError(ValueError):
    """A period label does not fit its declared frequency."""


def parse_period(label: str, frequency: str) -> tuple[str, pd.Timestamp, pd.Timestamp]:
    """Return (standard label, start date, end date) for a period label of the given frequency."""
    s = str(label).strip()
    if frequency == "A":
        m = _A.match(s)
        if not m:
            raise PeriodError(f"{s!r} is not an annual period")
        y = int(m.group(1))
        return f"{y}", pd.Timestamp(y, 1, 1), pd.Timestamp(y, 12, 31)
    if frequency == "Q":
        m = _Q.match(s)
        if not m:
            raise PeriodError(f"{s!r} is not a quarterly period")
        p = pd.Period(year=int(m.group(1)), quarter=int(m.group(2)), freq="Q")
        return str(p), p.start_time.normalize(), p.end_time.normalize()
    if frequency == "M":
        m = _M.match(s)
        if not m or not 1 <= int(m.group(2)) <= 12:
            raise PeriodError(f"{s!r} is not a monthly period")
        p = pd.Period(year=int(m.group(1)), month=int(m.group(2)), freq="M")
        return p.strftime("%Y-%m"), p.start_time.normalize(), p.end_time.normalize()
    if frequency in ("D", "E"):
        m = _D.match(s)
        if not m:
            raise PeriodError(f"{s!r} is not a date")
        d = pd.Timestamp(s)
        return d.strftime("%Y-%m-%d"), d, d
    raise PeriodError(f"Unknown frequency {frequency!r}")


def to_number(value: object) -> float:
    """Parse numbers written as 1,234.5 / (1,234) / 1 234 / 12.5% / '-' (missing). Never guesses."""
    if value is None:
        return np.nan
    if isinstance(value, (int, float, np.integer, np.floating)):
        return float(value)
    s = str(value).strip()
    if s in ("", "-", "–", "..", "n.a.", "NaN", "nan", "NA"):
        return np.nan
    neg = s.startswith("(") and s.endswith(")")
    s = s.strip("()").replace(",", "").replace(" ", "").replace(" ", "").rstrip("%")
    v = float(s)
    return -v if neg else v


def clean_observations(obs: pd.DataFrame) -> pd.DataFrame:
    """Standard period labels and dates, numeric values; drops rows without a value.

    Rows whose period cannot be parsed raise PeriodError: a malformed period means the loader or the
    source changed, which must be fixed rather than skipped.
    """
    out = obs.copy()
    out["value"] = out["value"].map(to_number).astype(float)
    out = out[out["value"].notna()].copy()
    parsed = [parse_period(p, f) for p, f in zip(out["period"], out["frequency"], strict=True)]
    out["period"] = [p[0] for p in parsed]
    out["period_start"] = pd.to_datetime([p[1] for p in parsed])
    out["period_end"] = pd.to_datetime([p[2] for p in parsed])
    out["note"] = out["note"].fillna("").astype(str)
    return out.reset_index(drop=True)
