"""Lesson 7.5: a condition guess from the listing photos, checked in Python, and nothing from eBay saved."""
import sys

import pytest
import requests

from conftest import FakeResponse
from test_fair_price import add_prices
from test_filter_deals import sold_by
from test_score_listings import saved_text

MODULES = ("fair_price", "deal_score", "score_listings", "filter_deals", "check_condition")


def with_photos(item, n):
    item["image"] = {"imageUrl": f"https://i.ebayimg.com/images/g/front{n}/s-l1600.jpg"}
    item["additionalImages"] = [{"imageUrl": f"https://i.ebayimg.com/images/g/back{n}/s-l1600.jpg"}]
    return item


@pytest.fixture
def check(prices_db, monkeypatch):
    for name in MODULES:
        monkeypatch.delitem(sys.modules, name, raising=False)
    import check_condition
    return check_condition


def test_valid_json_is_parsed(check):
    text = ('```json\n{"condition": "Lightly Played", "confidence": 0.6,\n'
            ' "flaws": ["whitening on two back corners"]}\n```')
    assert check.parse_verdict(text) == {
        "condition": "Lightly Played", "confidence": 0.6,
        "flaws": ["whitening on two back corners"]}


@pytest.mark.parametrize("text", [
    "It looks Near Mint to me.",                                  # no JSON
    '{"condition": "Near Mint", "confidence": 0.8',               # cut off
    '{"condition": "Mint", "confidence": 0.9, "flaws": []}',       # not on the scale
    '{"condition": "unsure", "confidence": 0, "flaws": []}',       # the model is unsure
    '{"condition": "Near Mint", "confidence": 1.7, "flaws": []}',  # confidence over 1
    '{"condition": "Near Mint", "confidence": "high"}',            # not a number
    '{"condition": "Near Mint"}',                                  # no confidence
    '{"condition": "Near Mint", "confidence": 0.5, "flaws": "none"}',  # flaws not a list
    None,                                                          # empty answer
])
def test_bad_json_gives_unsure(check, text):
    assert check.parse_verdict(text) == {"condition": "unsure", "confidence": 0.0, "flaws": []}


def test_no_photos_no_request(check):
    assert check.check_condition([])["condition"] == "unsure"     # requests.post still raises


def test_request_has_the_photos_and_the_model_and_nothing_is_saved(prices_db, repo, run,
                                                                    monkeypatch, capsys):
    for name in MODULES:
        monkeypatch.delitem(sys.modules, name, raising=False)
    add_prices(prices_db, [(0, 950.0), (1, 960.0), (2, 940.0), (3, 2375.0)])  # median 955
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-key")
    monkeypatch.setenv("CONDITION_MODEL", "test/vision-model")
    listings = [with_photos(sold_by("800.00", 1, "99.5", 1200), 1),   # a deal
                with_photos(sold_by("859.50", 2, "98.0", 100), 2),    # a deal
                with_photos(sold_by("940.00", 4, "99.0", 2000), 4)]   # not a deal
    answers = ['{"condition": "Lightly Played", "confidence": 0.6, '
               '"flaws": ["whitening on two back corners", "small scratch on the holo"]}',
               "Sorry, the photos are too small to judge."]
    asked = []

    def fake_post(url, **kwargs):
        if url.startswith("https://openrouter.ai/"):
            asked.append((url, kwargs))
            return FakeResponse({"choices": [{"message": {"content": answers.pop(0)}}]})
        return FakeResponse({"access_token": "t", "expires_in": 7200})   # eBay token

    monkeypatch.setattr(requests, "post", fake_post)
    monkeypatch.setattr(requests, "get", lambda *a, **k: FakeResponse(
        {"itemSummaries": list(listings)}))

    run("check_condition.py")

    assert capsys.readouterr().out.splitlines() == [
        "20.0",  # deal_score.py's own 6.1 example
        "  16.2    800.00  Lightly Played (60%)  https://www.ebay.com/itm/1",
        "        - whitening on two back corners",
        "        - small scratch on the holo",
        "  10.0    859.50  unsure (0%)  https://www.ebay.com/itm/2",
    ]
    assert len(asked) == 2, "only the two deals go to the model"
    url, kwargs = asked[0]
    assert url == "https://openrouter.ai/api/v1/chat/completions"
    assert kwargs["headers"]["Authorization"] == "Bearer test-openrouter-key"
    body = kwargs["json"]
    assert body["model"] == "test/vision-model"
    assert body["provider"] == {"data_collection": "deny"}
    (message,) = body["messages"]
    assert message["role"] == "user"
    text, *images = message["content"]
    assert text["type"] == "text" and "TCGplayer" in text["text"]
    assert images == [
        {"type": "image_url", "image_url": {"url": "https://i.ebayimg.com/images/g/front1/s-l1600.jpg"}},
        {"type": "image_url", "image_url": {"url": "https://i.ebayimg.com/images/g/back1/s-l1600.jpg"}},
    ]

    saved = saved_text(repo)
    for n in (1, 2, 4):
        for value in (f"ebay.com/itm/{n}", f"99887766{n}", f"test listing {n}", f"seller{n}",
                      f"front{n}", f"back{n}"):
            assert value.encode() not in saved, f"eBay data saved: {value}"
