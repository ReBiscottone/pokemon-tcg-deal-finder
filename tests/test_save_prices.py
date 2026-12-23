"""Lesson 6.5: one row per card per day, and a card without a price is skipped."""
import sqlite3

import pytest

import save_prices

MARKET = {"610516": 1011.54, "590027": 208.16, "590026": 18.81, "590025": 4.99}


def fake_card(prices):
    return lambda tcg_id, key: {"prices": {"market": prices[tcg_id]}}


def rows(path):
    con = sqlite3.connect(path)
    out = dict(con.execute("SELECT card_id, price_usd FROM prices").fetchall())
    con.close()
    return out


def test_first_run_saves_4_prices(prices_db, monkeypatch, capsys):
    monkeypatch.setattr(save_prices, "card", fake_card(MARKET))
    save_prices.main(prices_db)
    assert capsys.readouterr().out == "saved 4 prices\n"
    assert len(rows(prices_db)) == 4


def test_second_run_same_day_updates_the_same_rows(prices_db, monkeypatch):
    monkeypatch.setattr(save_prices, "card", fake_card(MARKET))
    save_prices.main(prices_db)
    monkeypatch.setattr(save_prices, "card", fake_card({**MARKET, "590027": 210.00}))
    save_prices.main(prices_db)
    saved = rows(prices_db)
    assert len(saved) == 4
    assert saved["sv08-238"] == 210.00


def test_card_without_a_price_is_skipped(prices_db, monkeypatch, capsys):
    monkeypatch.setattr(save_prices, "card", fake_card({**MARKET, "590025": None}))
    save_prices.main(prices_db)
    assert capsys.readouterr().out == "saved 3 prices\n"
    assert "sv08-057" not in rows(prices_db)


def test_plain_insert_twice_fails(prices_db):
    con = sqlite3.connect(prices_db)
    con.execute("INSERT INTO prices VALUES ('sv08-238', date('now'), 208.16)")
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE constraint failed"):
        con.execute("INSERT INTO prices VALUES ('sv08-238', date('now'), 208.16)")
