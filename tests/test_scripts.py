"""Each lesson script runs as a whole file and prints what its slide shows."""
import requests

from conftest import ROOT, FakeResponse, query


def test_deal_score_prints_20(run, capsys):
    run("deal_score.py")
    assert capsys.readouterr().out == "20.0\n"


def test_setup_prints_the_join(run, capsys):
    run("setup.py")
    assert capsys.readouterr().out.splitlines() == [
        "('Umbreon ex', '161', 925.17)",
        "('Pikachu ex', '238', 205.89)",
        "('Pikachu ex', '219', 20.23)",
        "('Pikachu ex', '057', 4.99)",
    ]


def test_ebay_token_prints_expires_in(run, monkeypatch, capsys):
    posts = []
    monkeypatch.setattr(requests, "post", lambda *a, **k: posts.append(k) or FakeResponse(
        {"access_token": "t", "expires_in": 7200}))
    run("ebay_token.py")
    assert capsys.readouterr().out == "7200\n"
    assert posts[0]["auth"] == ("test-id", "test-secret")


def test_fetch_card_prints_card_price_and_credits(run, monkeypatch, capsys):
    calls = []
    charizard = {"name": "Charizard", "setName": "Base Set", "cardNumber": "004/102",
                 "prices": {"market": 910.75}}
    monkeypatch.setattr(requests, "get", lambda *a, **k: calls.append(k) or FakeResponse(
        {"data": [charizard]}, headers={"X-RateLimit-Daily-Remaining": "99"}))
    run("fetch_card.py")
    assert capsys.readouterr().out == "Charizard Base Set 004/102\nmarket: 910.75\nleft: 99\n"
    assert calls[0]["params"] == {"search": "charizard base set", "limit": 1}
    assert calls[0]["headers"] == {"Authorization": "Bearer test-key"}


def test_ebay_search_prints_listings_and_saves_nothing(run, repo, monkeypatch, capsys):
    calls = []
    listing = {"price": {"value": "350.00"}, "condition": "Ungraded",
               "itemWebUrl": "https://www.ebay.com/itm/1"}
    monkeypatch.setattr(requests, "post", lambda *a, **k: FakeResponse(
        {"access_token": "t", "expires_in": 7200}))
    monkeypatch.setattr(requests, "get", lambda *a, **k: calls.append(k) or FakeResponse(
        {"itemSummaries": [listing]}))
    run("ebay_search.py")
    assert capsys.readouterr().out == "350.00 Ungraded\nhttps://www.ebay.com/itm/1\n"
    assert calls[0]["headers"]["Authorization"] == "Bearer t"
    assert calls[0]["params"]["limit"] == 5
    assert not (repo / "cache.db").exists()


def test_cache_run_twice_costs_1_credit(run, repo, monkeypatch, capsys):
    calls = []
    charizard = {"name": "Charizard", "prices": {"market": 910.75}}
    monkeypatch.setattr(requests, "get", lambda *a, **k: calls.append(k) or FakeResponse(
        {"data": charizard}))
    repo_had_cache_db = (ROOT / "cache.db").exists()
    run("cache.py")
    assert capsys.readouterr().out == "From the API: 1 credit\nCharizard\nmarket: 910.75\n"
    run("cache.py")
    assert capsys.readouterr().out == "From cache.db: 0 credits\nCharizard\nmarket: 910.75\n"
    assert len(calls) == 1
    assert calls[0]["params"] == {"tcgPlayerId": "42382"}
    assert (repo / "cache.db").exists()
    assert (ROOT / "cache.db").exists() == repo_had_cache_db


def test_setup_ids_adds_4_ids_and_clears_prices(run, repo, capsys):
    run("setup.py")
    run("setup_ids.py")
    assert capsys.readouterr().out.splitlines()[-1] == "added 4 tcgplayer ids, old prices deleted"
    db = repo / "prices.db"
    assert query(db, "SELECT count(*) FROM cards WHERE tcgplayer_id IS NOT NULL") == [(4,)]
    assert query(db, "SELECT count(*) FROM prices") == [(0,)]
