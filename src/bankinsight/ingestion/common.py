"""Shared definitions for all loaders.

Every loader returns observations in one long format (OBS_COLUMNS). ``period`` is the label used by
the source (2024, 2024-Q4, 2024-12, 2024-11-18), normalised later by processing.cleaning.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pandas as pd

OBS_COLUMNS = ["indicator_id", "period", "frequency", "value", "unit", "source_id", "source_series", "note"]


@dataclass
class LoadResult:
    """Observations plus a record of what was found or missing for each requested indicator."""

    source_id: str
    observations: pd.DataFrame
    availability: list[dict[str, Any]] = field(default_factory=list)
    files: list[dict[str, Any]] = field(default_factory=list)

    @staticmethod
    def empty_frame() -> pd.DataFrame:
        return pd.DataFrame(columns=OBS_COLUMNS)


def availability_row(indicator_id: str, source_id: str, status: str, n: int = 0, first: str | None = None,
                     last: str | None = None, detail: str = "") -> dict[str, Any]:
    return {"indicator_id": indicator_id, "source_id": source_id, "status": status, "observations": n,
            "first_period": first, "last_period": last, "detail": detail}


def summarise(indicator_id: str, source_id: str, frame: pd.DataFrame, detail: str = "") -> dict[str, Any]:
    if frame.empty:
        return availability_row(indicator_id, source_id, "unavailable", detail=detail or "no observations returned")
    periods = sorted(frame["period"].astype(str))
    return availability_row(indicator_id, source_id, "available", len(frame), periods[0], periods[-1], detail)
