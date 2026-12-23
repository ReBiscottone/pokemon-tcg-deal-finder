"""Lesson 6.6: 90 cards a day, the whole set in 4 days, and 0 credits on a second run."""
import sqlite3

import pytest

import track_set
from conftest import FakeResponse, days_ago

SET_SIZE = 347


def fake_set():
    """347 cards, sorted by card number, highest first. Umbreon ex is the 6.5 card."""
    cards = [{"tcgPlayerId": str(700000 + i), "name": f"Card {i}",
              "setName": "SV: Prismatic Evolutions", "cardNumber": str(i),
              "prices": {"market": 1.0 + i}} for i in range(SET_SIZE)]
    cards[10] = {**cards[10], "tcgPlayerId": "610516", "name": "Umbreon ex",
                 "cardNumber": "161/131", "prices": {"market": 1011.54}}
    return cards


@pytest.fixture
def api(monkeypatch):
    cards, calls = fake_set(), []

    def get(url, headers, params, timeout):
        calls.append(params)
        start, size = params["offset"], params["limit"]
        return FakeResponse({"data": cards[start:start + size],
                             "metadata": {"total": SET_SIZE, "hasMore": start + size < SET_SIZE}},
                            headers={"X-RateLimit-Daily-Remaining": str(100 - size)})

    monkeypatch.setattr(track_set.requests, "get", get)
    return calls


def query(path, sql):
    con = sqlite3.connect(path)
    out = con.execute(sql).fetchall()
    con.close()
    return out


def test_first_day_saves_90_and_remembers_the_offset(prices_db, api, capsys):
    track_set.main(prices_db)
    assert capsys.readouterr().out == "saved 90 prices, next page starts at 90, credits left 10\n"
    assert query(prices_db, "SELECT set_id, next_offset FROM progress") == [("23821", 90)]


def test_second_run_same_day_spends_0_credits(prices_db, api):
    track_set.main(prices_db)
    with pytest.raises(SystemExit, match="Already ran today: 0 credits spent."):
        track_set.main(prices_db)
    assert len(api) == 1


def test_four_days_price_the_whole_set_then_start_again(prices_db, api, capsys):
    for _ in range(5):
        track_set.main(prices_db)
        days_ago(prices_db, 1)
    out = capsys.readouterr().out.splitlines()
    assert [line.split(",")[0] for line in out] == ["saved 90 prices"] * 3 + ["saved 77 prices",
                                                                             "saved 90 prices"]
    assert [p["offset"] for p in api] == [0, 90, 180, 270, 0]
    priced = query(prices_db, "SELECT count(DISTINCT card_id) FROM prices "
                              "WHERE card_id NOT LIKE 'sv08-%'")
    assert priced == [(SET_SIZE,)]


def test_umbreon_ex_from_6_5_is_not_added_twice(prices_db, api):
    track_set.main(prices_db)
    assert query(prices_db, "SELECT card_id FROM cards WHERE tcgplayer_id = '610516'") == [
        ("sv08.5-161",)]
    assert query(prices_db, "SELECT price_usd FROM prices WHERE card_id = 'sv08.5-161'") == [
        (1011.54,)]
    assert query(prices_db, "PRAGMA foreign_key_check") == []


def test_failed_call_keeps_the_offset(prices_db, monkeypatch):
    monkeypatch.setattr(track_set.requests, "get", lambda *a, **k: FakeResponse({}, 429))
    with pytest.raises(RuntimeError):
        track_set.main(prices_db)
    assert query(prices_db, "SELECT * FROM progress") == []
