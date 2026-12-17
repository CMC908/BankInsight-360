"""Build BankInsight_360_Zambia_Complete.zip and test it by extracting and checking its contents.

Included: source, config, dashboards, SQL, docs, tests, notebooks, scripts, the processed data and raw
source files (so the dashboard works offline), generated reports, forecasts and benchmarks.
Excluded: .env (secrets), .venv, caches, logs, .git.
"""

import hashlib
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "BankInsight_360_Zambia_Complete"
EXCLUDE_DIRS = {".venv", "venv", "__pycache__", ".pytest_cache", ".ruff_cache", ".ipynb_checkpoints", ".git", "dist", "logs"}
EXCLUDE_FILES = {".env", ".DS_Store", "Thumbs.db"}
REQUIRED = ["README.md", "START_HERE.md", "LICENSE", ".env.example", "requirements.txt", "pyproject.toml", "Dockerfile",
            "docker-compose.yml", "app.py", "config/settings.yaml", "config/indicators.yaml", "config/sources.yaml",
            "sql/schema.sql", "docs/data_availability_report.md", "docs/limitations.md", "data/processed/observations.parquet",
            "src/bankinsight/pipeline.py", "dashboards/executive_overview.py", "tests/test_forecasting.py"]


def files() -> list[Path]:
    out = []
    for p in sorted(ROOT.rglob("*")):
        rel = p.relative_to(ROOT)
        if p.is_dir() or any(part in EXCLUDE_DIRS for part in rel.parts) or p.name in EXCLUDE_FILES or p.suffix == ".zip":
            continue
        out.append(p)
    return out


def main() -> int:
    dest = ROOT.parent / f"{NAME}.zip"
    fl = files()
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in fl:
            z.write(p, f"{NAME}/{p.relative_to(ROOT).as_posix()}")
    print(f"Wrote {dest} ({dest.stat().st_size / 1e6:.1f} MB, {len(fl)} files)")
    # extraction test
    with tempfile.TemporaryDirectory() as td, zipfile.ZipFile(dest) as z:
        bad = z.testzip()
        if bad:
            print("CORRUPT member:", bad)
            return 1
        z.extractall(td)
        base = Path(td) / NAME
        missing = [r for r in REQUIRED if not (base / r).exists()]
        leaked = [n for n in z.namelist() if n.endswith("/.env") or "/.venv/" in n]
        mismatched = [p for p in fl[:200] if hashlib.sha256(p.read_bytes()).hexdigest()
                      != hashlib.sha256((base / p.relative_to(ROOT)).read_bytes()).hexdigest()]
        print(f"Extraction test: {len(z.namelist())} members, missing required: {missing or 'none'}, "
              f"secrets/venv included: {leaked or 'none'}, checksum mismatches: {len(mismatched)}")
        if missing or leaked or mismatched:
            return 1
    print("PACKAGE OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
