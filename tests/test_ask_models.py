"""Lesson 7.6: several models vote on condition, and nothing from eBay is saved."""
import sys

import pytest
import requests

from conftest import FakeResponse
from test_check_condition import with_photos
from test_fair_price import add_prices
from test_filter_deals import sold_by
from test_score_listings import saved_text

MODULES = ("fair_price", "deal_score", "score_listings", "filter_deals", "check_condition",
           "ask_models")
UNSURE = {"condition": "unsure", "confidence": 0.0, "flaws": []}


def v(condition, confidence, *flaws):
    return {"condition": condition, "confidence": confidence, "flaws": list(flaws)}


def want(condition, confidence, *flaws):
    return v(condition, pytest.approx(confidence), *flaws)      # floats: 0.6 + 0.8 != 1.4


@pytest.fixture
def ask(prices_db, monkeypatch):
    for name in MODULES:
        monkeypatch.delitem(sys.modules, name, raising=False)
    import ask_models
    return ask_models


def test_majority_wins_with_median_confidence_and_every_flaw(ask):
    verdicts = [v("Lightly Played", 0.6, "whitening on two back corners"),
                v("Lightly Played", 0.8, "small scratch on the holo",
                  "whitening on two back corners"),
                v("Near Mint", 0.9)]
    assert ask.combine(verdicts) == want("Lightly Played", 0.7,
                                         "whitening on two back corners",
                                         "small scratch on the holo")


def test_flaws_come_from_every_good_answer(ask):
    verdicts = [v("Near Mint", 0.7), v("Near Mint", 0.5), v("Lightly Played", 0.6, "dent")]
    assert ask.combine(verdicts) == want("Near Mint", 0.6, "dent")


def test_your_turn_answer(ask):
    verdicts = [v("Near Mint", 0.9), v("Near Mint", 0.7), v("Lightly Played", 0.8, "dent")]
    assert ask.combine(verdicts) == want("Near Mint", 0.8, "dent")


def test_two_good_answers_that_agree_are_enough(ask):
    assert ask.combine([v("Near Mint", 0.7), UNSURE, v("Near Mint", 0.9)]) == want("Near Mint", 0.8)


@pytest.mark.parametrize("verdicts", [
    [v("Near Mint", 0.9), v("Lightly Played", 0.6), v("Damaged", 0.5)],   # three-way tie
    [v("Near Mint", 0.9), v("Lightly Played", 0.6), UNSURE],              # one-one tie
    [v("Near Mint", 0.9), UNSURE, UNSURE],                                # one good answer
    [UNSURE, UNSURE, UNSURE],                                             # no good answer
    [],                                                                   # no model
])
def test_tie_or_too_few_answers_gives_unsure(ask, verdicts):
    assert ask.combine(verdicts) == UNSURE


def test_a_failed_request_counts_as_unsure(ask, monkeypatch):
    def down(*args, **kwargs):
        raise requests.ConnectionError("model down")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-key")
    monkeypatch.setattr(requests, "post", down)
    assert ask.ask("test/model-a", ["https://i.ebayimg.com/x.jpg"]) == UNSURE


def status(code):
    r = requests.Response()
    r.status_code, r.url = code, "https://openrouter.ai/api/v1/chat/completions"
    return r


def test_a_missing_key_stops_the_run(ask, monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    with pytest.raises(KeyError):
        ask.ask("test/model-a", ["https://i.ebayimg.com/x.jpg"])


@pytest.mark.parametrize("code", [401, 403])
def test_a_bad_key_stops_the_run(ask, monkeypatch, code):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-key")
    monkeypatch.setattr(requests, "post", lambda *a, **k: status(code))
    with pytest.raises(requests.HTTPError):
        ask.ask("test/model-a", ["https://i.ebayimg.com/x.jpg"])


@pytest.mark.parametrize("code", [400, 402, 500])
def test_an_http_error_prints_the_code_and_counts_as_unsure(ask, monkeypatch, capsys, code):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-key")
    monkeypatch.setattr(requests, "post", lambda *a, **k: status(code))
    assert ask.ask("test/model-a", ["https://i.ebayimg.com/x.jpg"]) == UNSURE
    assert capsys.readouterr().err == f"test/model-a: HTTP {code}\n"


@pytest.mark.parametrize("body", [{"choices": None}, {}, {"choices": []}])
def test_no_choices_counts_as_unsure(ask, monkeypatch, body):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-key")
    monkeypatch.setattr(requests, "post", lambda *a, **k: FakeResponse(body))
    assert ask.ask("test/model-a", ["https://i.ebayimg.com/x.jpg"]) == UNSURE


def test_no_photos_no_request(ask):
    verdicts, verdict = ask.ask_models([], ["test/model-a", "test/model-b"])
    assert verdicts == [UNSURE, UNSURE] and verdict == UNSURE    # requests.post still raises


def test_each_model_gets_the_same_request_and_nothing_is_saved(prices_db, repo, run,
                                                                monkeypatch, capsys):
    for name in MODULES:
        monkeypatch.delitem(sys.modules, name, raising=False)
    add_prices(prices_db, [(0, 950.0), (1, 960.0), (2, 940.0), (3, 2375.0)])  # median 955
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-key")
    monkeypatch.setenv("CONDITION_MODELS", "test/model-a, test/model-b,test/model-c,")  # empty name skipped
    listings = [with_photos(sold_by("800.00", 1, "99.5", 1200), 1),   # a deal
                with_photos(sold_by("859.50", 2, "98.0", 100), 2),    # a deal
                with_photos(sold_by("940.00", 4, "99.0", 2000), 4)]   # not a deal
    answers = {
        "test/model-a": ['{"condition": "Lightly Played", "confidence": 0.6, '
                         '"flaws": ["whitening on two back corners"]}',
                         '{"condition": "Near Mint", "confidence": 0.8, "flaws": []}'],
        "test/model-b": ['{"condition": "Lightly Played", "confidence": 0.8, '
                         '"flaws": ["small scratch on the holo"]}',
                         '{"condition": "Lightly Played", "confidence": 0.5, "flaws": []}'],
        "test/model-c": ['{"condition": "Near Mint", "confidence": 0.9, "flaws": []}',
                         "Sorry, the photos are too small to judge."],
    }
    asked = []

    def fake_post(url, **kwargs):
        if url.startswith("https://openrouter.ai/"):
            asked.append(kwargs["json"])
            answer = answers[kwargs["json"]["model"]].pop(0)
            return FakeResponse({"choices": [{"message": {"content": answer}}]})
        return FakeResponse({"access_token": "t", "expires_in": 7200})   # eBay token

    monkeypatch.setattr(requests, "post", fake_post)
    monkeypatch.setattr(requests, "get", lambda *a, **k: FakeResponse(
        {"itemSummaries": list(listings)}))

    run("ask_models.py")

    assert capsys.readouterr().out.splitlines() == [
        "20.0",  # deal_score.py's own 6.1 example
        "  16.2    800.00  Lightly Played (70%)  https://www.ebay.com/itm/1",
        "        votes: Lightly Played, Lightly Played, Near Mint",
        "        - whitening on two back corners",
        "        - small scratch on the holo",
        "  10.0    859.50  unsure (0%)  https://www.ebay.com/itm/2",
        "        votes: Near Mint, Lightly Played, unsure",
    ]
    assert [body["model"] for body in asked] == ["test/model-a", "test/model-b", "test/model-c"] * 2
    for body in asked:
        assert body["provider"] == {"data_collection": "deny"}
    assert asked[0]["messages"] == asked[1]["messages"] == asked[2]["messages"]

    saved = saved_text(repo)
    for n in (1, 2, 4):
        for value in (f"ebay.com/itm/{n}", f"99887766{n}", f"test listing {n}", f"seller{n}",
                      f"front{n}", f"back{n}"):
            assert value.encode() not in saved, f"eBay data saved: {value}"
