"""Smoke test: every dashboard page renders without exceptions (Streamlit AppTest).

Needs processed data (data/processed/observations.parquet, created by scripts/update_data.py or shipped in the
project ZIP); skipped otherwise.
"""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PAGES = sorted((ROOT / "dashboards").glob("*.py"))
HAS_DATA = (ROOT / "data" / "processed" / "observations.parquet").exists()


@pytest.mark.skipif(not HAS_DATA, reason="no processed data")
@pytest.mark.parametrize("page", PAGES, ids=[p.stem for p in PAGES])
def test_page_renders(page):
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(page), default_timeout=300)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert at.title, "page has no title"


def test_all_pages_registered():
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    for p in PAGES:
        assert f'"{p.name}"' in app, f"{p.name} not in app.py navigation"
