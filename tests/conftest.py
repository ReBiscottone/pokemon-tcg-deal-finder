"""Shared test setup: a fresh prices.db and cache, and no real HTTP call."""
import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import cache  # noqa: E402


class FakeResponse:
    def __init__(self, body, status=200, headers=None):
        self.body, self.status_code, self.headers = body, status, headers or {}

    def json(self):
        return self.body

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


@pytest.fixture(autouse=True)
def clean_cache(monkeypatch):
    """Each test gets an empty in-memory cache and no eBay token."""
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE cache (key TEXT PRIMARY KEY, saved REAL, body TEXT)")
    monkeypatch.setattr(cache, "db", db)
    monkeypatch.setattr(cache, "_token", None)
    monkeypatch.setattr(cache, "_expires_at", 0.0)
    monkeypatch.setenv("POKEMONPRICETRACKER_API_KEY", "test-key")


@pytest.fixture
def prices_db(tmp_path):
    """prices.db after setup_db.sql (5.4) and add_ids.sql (6.5)."""
    path = tmp_path / "prices.db"
    con = sqlite3.connect(path)
    con.executescript((ROOT / "setup_db.sql").read_text())
    con.executescript((ROOT / "add_ids.sql").read_text())
    con.close()
    return path


def days_ago(path, days):
    """Move every saved date back, as if the runs had happened earlier."""
    con = sqlite3.connect(path)
    with con:
        # Two steps, so a moved row never meets an older row with the same key.
        con.execute("UPDATE prices SET price_date = date(price_date, ?) || '~'", (f"-{days} day",))
        con.execute("UPDATE prices SET price_date = rtrim(price_date, '~')")
        con.execute("UPDATE progress SET last_run = date(last_run, ?)", (f"-{days} day",))
    con.close()
