"""Lesson 6.4: the cache saves credits, and eBay answers are never saved."""
import importlib
import time

import pytest
import requests

from conftest import FakeResponse

CARD = {"tcgPlayerId": "610516", "name": "Umbreon ex", "prices": {"market": 1011.54}}


@pytest.fixture
def cache(repo):
    """cache.py from the test's own folder, with an empty cache.db and no eBay token."""
    return importlib.import_module("cache")


def test_second_lookup_costs_no_credit(cache, monkeypatch):
    calls = []
    monkeypatch.setattr(requests, "get",
                        lambda *a, **k: calls.append(k) or FakeResponse({"data": CARD}))
    assert cache.card("610516", "key") == CARD
    assert cache.card("610516", "key") == CARD
    assert len(calls) == 1


def test_expired_answer_is_fetched_again(cache, monkeypatch):
    calls = []
    monkeypatch.setattr(requests, "get",
                        lambda *a, **k: calls.append(k) or FakeResponse({"data": CARD}))
    cache.card("610516", "key")
    cache.db.execute("UPDATE cache SET saved = ?", (time.time() - cache.TTL - 1,))
    cache.card("610516", "key")
    assert len(calls) == 2


def test_per_minute_limit_waits_and_tries_once_more(cache, monkeypatch):
    answers = [FakeResponse({"limitType": "per_minute"}, 429, {"Retry-After": "7"}),
               FakeResponse({"data": CARD})]
    slept = []
    monkeypatch.setattr(requests, "get", lambda *a, **k: answers.pop(0))
    monkeypatch.setattr(time, "sleep", slept.append)
    assert cache.card("610516", "key") == CARD
    assert slept == [7]


def test_daily_limit_stops_the_run(cache, monkeypatch):
    monkeypatch.setattr(requests, "get",
                        lambda *a, **k: FakeResponse({"limitType": "daily"}, 429))
    with pytest.raises(SystemExit, match="00:00 UTC"):
        cache.card("610516", "key")


def test_ebay_token_is_reused_until_it_expires(cache, monkeypatch):
    posts = []
    monkeypatch.setattr(requests, "post", lambda *a, **k: posts.append(k) or FakeResponse(
        {"access_token": f"t{len(posts)}", "expires_in": 7200}))
    assert cache.ebay_token() == cache.ebay_token() == "t1"
    assert posts[0]["auth"] == ("test-id", "test-secret")
    monkeypatch.setattr(cache, "_expires_at", time.time() - 1)
    assert cache.ebay_token() == "t2"


def test_ebay_401_gets_one_new_token_and_one_retry(cache, monkeypatch):
    posts = []
    monkeypatch.setattr(requests, "post", lambda *a, **k: posts.append(k) or FakeResponse(
        {"access_token": f"t{len(posts)}", "expires_in": 7200}))
    answers, sent = [FakeResponse({}, 401), FakeResponse({"itemSummaries": []})], []
    monkeypatch.setattr(requests, "get",
                        lambda *a, **k: sent.append(k["headers"]["Authorization"]) or answers.pop(0))
    assert cache.ebay_search({"q": "x"}) == {"itemSummaries": []}
    assert sent == ["Bearer t1", "Bearer t2"]


def test_cache_never_holds_ebay_answers(cache, monkeypatch):
    monkeypatch.setattr(requests, "post", lambda *a, **k: FakeResponse(
        {"access_token": "t", "expires_in": 7200}))
    monkeypatch.setattr(requests, "get", lambda *a, **k: FakeResponse(
        {"data": CARD, "itemSummaries": []}))
    cache.card("610516", "key")
    cache.ebay_search({"q": "x"})
    keys = [k for (k,) in cache.db.execute("SELECT key FROM cache")]
    assert keys == ["ppt:610516"]
