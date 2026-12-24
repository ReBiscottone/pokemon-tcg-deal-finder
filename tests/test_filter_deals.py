"""Lesson 7.3: price and condition go into the eBay search, the deal score and seller checks run in Python, and nothing from eBay is saved."""
import sys

import requests

from conftest import FakeResponse
from test_fair_price import add_prices
from test_score_listings import listing, saved_text


def sold_by(price, n, percent, score):
    item = listing(price, n)
    item["seller"] = {"username": f"seller{n}", "feedbackPercentage": percent, "feedbackScore": score}
    return item


def test_budget_condition_and_seller_filters(prices_db, repo, run, monkeypatch, capsys):
    for name in ("fair_price", "deal_score", "score_listings"):
        monkeypatch.delitem(sys.modules, name, raising=False)
    add_prices(prices_db, [(0, 950.0), (1, 960.0), (2, 940.0), (3, 2375.0)])  # median 955
    calls = []
    monkeypatch.setattr(requests, "post", lambda *a, **k: FakeResponse(
        {"access_token": "t", "expires_in": 7200}))
    monkeypatch.setattr(requests, "get", lambda *a, **k: calls.append(k) or FakeResponse(
        {"itemSummaries": [
            sold_by("800.00", 1, "99.5", 1200),  # kept
            sold_by("859.50", 2, "98.0", 100),   # kept: score 10.0, all three exactly at the limit
            sold_by("900.00", 3, "97.9", 5000),  # dropped: feedback under 98% (and score 5.8)
            sold_by("940.00", 4, "99.0", 2000),  # dropped: score 1.6, under 10
            sold_by("950.00", 5, "100.0", 99),   # dropped: feedback score under 100
            listing("960.00", 6),                # dropped: no seller data
        ]}))

    run("filter_deals.py")

    assert capsys.readouterr().out.splitlines() == [
        "20.0",  # deal_score.py's own 6.1 example
        "fair price: 955.00",
        "2 of 6 listings pass",
        "  16.2    800.00  https://www.ebay.com/itm/1",
        "  10.0    859.50  https://www.ebay.com/itm/2",
    ]
    params = calls[0]["params"]
    assert params["q"] == "umbreon ex 161/131"
    assert params["filter"] == "conditionIds:{4000},price:[..1000],priceCurrency:USD"
    saved = saved_text(repo)
    for n in range(1, 7):
        for value in (f"ebay.com/itm/{n}", f"99887766{n}", f"test listing {n}", f"seller{n}"):
            assert value.encode() not in saved, f"eBay data saved: {value}"


def test_import_of_score_listings_searches_nothing(prices_db, repo, monkeypatch, capsys):
    monkeypatch.delitem(sys.modules, "score_listings", raising=False)
    import score_listings  # requests.get still raises: no search on import

    rows = score_listings.scored_listings(
        {"itemSummaries": [listing("1000.00", 1), listing("800.00", 2)]}, 955.0)
    assert [(score, ask) for score, ask, item in rows] == [(16.2, 800.0), (-4.7, 1000.0)]
