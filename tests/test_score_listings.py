"""Lesson 7.2: listings are scored against the median and printed best first, and nothing from eBay is saved."""
import sqlite3
import sys

import requests

from conftest import FakeResponse
from test_fair_price import add_prices


def listing(price, n):
    return {"itemId": f"v1|99887766{n}|0", "title": f"Umbreon ex 161/131 test listing {n}",
            "price": {"value": price}, "condition": "Ungraded",
            "itemWebUrl": f"https://www.ebay.com/itm/{n}"}


def saved_text(repo):
    """Every byte the run left in the test folder, plus a text dump of each SQLite database."""
    out = b""
    for path in repo.rglob("*"):
        if path.is_file():
            out += path.read_bytes()
        if path.suffix == ".db":
            con = sqlite3.connect(path)
            out += "\n".join(con.iterdump()).encode()
            con.close()
    return out


def test_listings_scored_best_first_and_nothing_saved(prices_db, repo, run, monkeypatch, capsys):
    for name in ("fair_price", "deal_score"):
        monkeypatch.delitem(sys.modules, name, raising=False)
    add_prices(prices_db, [(0, 950.0), (1, 960.0), (2, 940.0), (3, 2375.0)])  # median 955
    calls = []
    monkeypatch.setattr(requests, "post", lambda *a, **k: FakeResponse(
        {"access_token": "t", "expires_in": 7200}))
    monkeypatch.setattr(requests, "get", lambda *a, **k: calls.append(k) or FakeResponse(
        {"itemSummaries": [listing("1000.00", 1), listing("800.00", 2), listing("955.00", 3)]}))

    run("score_listings.py")

    assert capsys.readouterr().out.splitlines() == [
        "20.0",  # deal_score.py's own 6.1 example
        "fair price: 955.00",
        "  16.2    800.00  https://www.ebay.com/itm/2",
        "   0.0    955.00  https://www.ebay.com/itm/3",
        "  -4.7   1000.00  https://www.ebay.com/itm/1",
    ]
    assert calls[0]["params"]["q"] == "umbreon ex 161/131"
    saved = saved_text(repo)
    for n in (1, 2, 3):
        for value in (f"ebay.com/itm/{n}", f"99887766{n}", f"test listing {n}"):
            assert value.encode() not in saved, f"eBay data saved: {value}"
