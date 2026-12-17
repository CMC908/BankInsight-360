"""Check that BankInsight 360 is installed correctly. Prints a checklist; exit code 1 if a required check fails."""

import importlib
import platform
import sys

import _bootstrap  # noqa: F401

REQUIRED = ["pandas", "numpy", "pyarrow", "sqlalchemy", "psycopg", "plotly", "streamlit", "sklearn", "statsmodels",
            "yaml", "requests", "openpyxl", "reportlab", "pdfplumber", "dotenv"]


def main() -> int:
    ok = True
    print(f"Python {platform.python_version()} on {platform.system()} {platform.release()}")
    if sys.version_info < (3, 11):
        print("  [FAIL] Python 3.11 or newer is required")
        ok = False
    for m in REQUIRED:
        try:
            mod = importlib.import_module(m)
            print(f"  [ok]   {m} {getattr(mod, '__version__', '')}")
        except ImportError as exc:
            print(f"  [FAIL] {m}: {exc}")
            ok = False
    from bankinsight.utils.configuration import all_indicators, bank_reports, path, settings, sources

    try:
        n_ind, n_src, n_rep = len(all_indicators()), len(sources()), len(bank_reports()["reports"])
        print(f"  [ok]   configuration: {n_ind} indicators, {n_src} sources, {n_rep} bank reports")
        settings()
    except Exception as exc:  # noqa: BLE001
        print(f"  [FAIL] configuration: {exc}")
        ok = False
    from bankinsight.database import connection

    st = connection.status(connection.get_engine())
    if st["ok"]:
        print(f"  [ok]   PostgreSQL {st['server_version']}; schema ready: {st['schema_ready']}; observations: {st['observations']:,}")
    else:
        print(f"  [warn] PostgreSQL: {st['reason']} (the dashboard can still run from data/processed files)")
    obs = path("processed") / "observations.parquet"
    print(f"  [{'ok' if obs.exists() else 'warn'}]   processed data: {'present' if obs.exists() else 'missing - run scripts/update_data.py'}")
    print("RESULT:", "installation OK" if ok else "problems found (see FAIL lines)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
