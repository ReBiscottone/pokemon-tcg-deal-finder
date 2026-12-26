"""Lesson 6.5: one row per card per day, and a card without a price is skipped."""
import sqlite3
import sys

import pytest
import requests

from conftest import FakeResponse, query

MARKET = {"610516": 1011.54, "590027": 208.16, "590026": 18.81, "590025": 4.99}


def fake_api(monkeypatch, prices):
    """PokemonPriceTracker by id: one card per call, with the price from `prices`."""
    def get(url, params, **kwargs):
        return FakeResponse({"data": {"prices": {"market": prices[params["tcgPlayerId"]]}}})
    monkeypatch.setattr(requests, "get", get)


def rows(path):
    return dict(query(path, "SELECT card_id, price_usd FROM prices"))


def test_first_run_saves_4_prices(prices_db, run, monkeypatch, capsys):
    fake_api(monkeypatch, MARKET)
    run("save_prices.py")
    assert capsys.readouterr().out == "saved 4 prices\n"
    assert len(rows(prices_db)) == 4


def test_second_run_same_day_updates_the_same_rows(prices_db, repo, run, monkeypatch):
    fake_api(monkeypatch, MARKET)
    run("save_prices.py")
    # Empty the cache, so the second run really fetches the new price.
    sys.modules["cache"].db.close()
    (repo / "cache.db").unlink()
    monkeypatch.delitem(sys.modules, "cache", raising=False)
    fake_api(monkeypatch, {**MARKET, "590027": 210.00})
    run("save_prices.py")
    saved = rows(prices_db)
    assert len(saved) == 4
    assert saved["sv08-238"] == 210.00


def test_card_without_a_price_is_skipped(prices_db, run, monkeypatch, capsys):
    fake_api(monkeypatch, {**MARKET, "590025": None})
    run("save_prices.py")
    assert capsys.readouterr().out == "saved 3 prices\n"
    assert "sv08-057" not in rows(prices_db)


def test_plain_insert_twice_fails(prices_db):
    con = sqlite3.connect(prices_db)
    con.execute("INSERT INTO prices VALUES ('sv08-238', date('now'), 208.16)")
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE constraint failed"):
        con.execute("INSERT INTO prices VALUES ('sv08-238', date('now'), 208.16)")
    con.close()
