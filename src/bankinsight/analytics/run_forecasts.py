"""Run the configured forecasts (settings.yaml -> forecasting.candidates) and save results.

Outputs in outputs/forecasts/: forecast_summary.json, <id>_forecast.csv, <id>_backtest.csv, <id>_metrics.csv.
"""

from __future__ import annotations

import time
from typing import Any

import pandas as pd

from bankinsight.analytics.forecasting import LABEL, InsufficientDataError, run_forecast
from bankinsight.processing.transformations import series
from bankinsight.utils.configuration import all_indicators, path, settings
from bankinsight.utils.file_utils import utc_now, write_json
from bankinsight.utils.logging_config import get_logger

log = get_logger("forecast")


def run_all(obs: pd.DataFrame | None = None) -> dict[str, Any]:
    if obs is None:
        obs = pd.read_parquet(path("processed") / "observations.parquet")
    out = path("forecasts")
    cat = all_indicators()
    results, skipped = [], []
    for c in settings()["forecasting"]["candidates"]:
        ind = c["indicator"]
        s = series(obs, ind)
        s = s[s.index >= pd.Timestamp(c.get("start", "1900-01-01"))]
        t0 = time.perf_counter()
        try:
            r = run_forecast(s, ind, cat[ind]["frequency"], transform=c.get("transform"))
        except (InsufficientDataError, ValueError) as exc:
            skipped.append({"id": c["id"], "indicator_id": ind, "reason": str(exc)})
            log.warning("Forecast %s skipped: %s", c["id"], exc)
            continue
        r.forecast.to_csv(out / f"{c['id']}_forecast.csv", index=False)
        r.backtest.to_csv(out / f"{c['id']}_backtest.csv", index=False)
        r.metrics.to_csv(out / f"{c['id']}_metrics.csv")
        summ = r.summary() | {"id": c["id"], "unit": cat[ind]["unit"], "seconds": round(time.perf_counter() - t0, 2)}
        results.append(summ)
        log.info("Forecast %s: %s (beats naive: %s)", c["id"], r.chosen_model, r.beats_baseline)
    summary = {"generated_utc": utc_now(), "label": LABEL, "results": results, "skipped": skipped}
    write_json(out / "forecast_summary.json", summary)
    return summary


if __name__ == "__main__":
    import json

    print(json.dumps(run_all(), indent=2, default=str))
