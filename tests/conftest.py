"""Shared test setup: each test runs copies of the scripts in its own folder, with no real HTTP call.

The tests never import the scripts from the repo folder, so they never touch your real .env,
prices.db or cache.db.
"""
import runpy
import shutil
import sqlite3
import sys
from pathlib import Path

import dotenv
import pytest
import requests

ROOT = Path(__file__).resolve().parents[1]


class FakeResponse:
    def __init__(self, body, status=200, headers=None):
        self.body, self.status_code, self.headers = body, status, headers or {}

    def json(self):
        return self.body

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


def no_network(*args, **kwargs):
    raise AssertionError("a test tried a real HTTP call")


@pytest.fixture(autouse=True)
def repo(tmp_path, monkeypatch):
    """A copy of every script in tmp_path, test keys, and no .env file or network."""
    for script in ROOT.glob("*.py"):
        shutil.copy(script, tmp_path / script.name)
    monkeypatch.chdir(tmp_path)
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.delitem(sys.modules, "cache", raising=False)
    monkeypatch.setattr(dotenv, "load_dotenv", lambda *args, **kwargs: False)
    monkeypatch.setattr(requests, "get", no_network)
    monkeypatch.setattr(requests, "post", no_network)
    monkeypatch.setenv("POKEMONPRICETRACKER_API_KEY", "test-key")
    monkeypatch.setenv("EBAY_CLIENT_ID", "test-id")
    monkeypatch.setenv("EBAY_CLIENT_SECRET", "test-secret")
    return tmp_path


@pytest.fixture
def run(repo):
    """Run one script copy as a whole file, like `python <name>`."""
    def run_script(name):
        return runpy.run_path(str(repo / name), run_name="__main__")
    return run_script


@pytest.fixture
def prices_db(run, repo, capsys):
    """prices.db after setup.py (5.4) and setup_ids.py (6.5)."""
    run("setup.py")
    run("setup_ids.py")
    capsys.readouterr()  # drop the setup output
    return repo / "prices.db"


def query(path, sql):
    con = sqlite3.connect(path)
    out = con.execute(sql).fetchall()
    con.close()
    return out


def days_ago(path, days):
    """Move every saved date back, as if the runs had happened earlier."""
    con = sqlite3.connect(path)
    with con:
        # Two steps, so a moved row never meets an older row with the same key.
        con.execute("UPDATE prices SET price_date = date(price_date, ?) || '~'", (f"-{days} day",))
        con.execute("UPDATE prices SET price_date = rtrim(price_date, '~')")
        con.execute("UPDATE progress SET last_run = date(last_run, ?)", (f"-{days} day",))
    con.close()
