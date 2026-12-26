"""Lesson 7.4: one email per run with only the new deals, and only a hash of each item id is saved."""
import hashlib
import smtplib
import sys

import requests

from conftest import FakeResponse, query
from test_fair_price import add_prices
from test_filter_deals import sold_by
from test_score_listings import saved_text


class FakeSMTP:
    """Stands in for smtplib.SMTP: records every call, sends nothing."""
    sent = []

    def __init__(self, host, port, timeout=None):
        self.calls = [("connect", host, port)]

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def starttls(self):
        self.calls.append(("starttls",))

    def login(self, user, password):
        self.calls.append(("login", user, password))

    def send_message(self, msg):
        FakeSMTP.sent.append((self.calls + [("send",)], msg))


def test_new_deals_emailed_once_and_only_a_hash_saved(prices_db, repo, run, monkeypatch, capsys):
    for name in ("fair_price", "deal_score", "score_listings", "filter_deals"):
        monkeypatch.delitem(sys.modules, name, raising=False)
    add_prices(prices_db, [(0, 950.0), (1, 960.0), (2, 940.0), (3, 2375.0)])  # median 955
    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("SMTP_PORT", "587")
    monkeypatch.setenv("SMTP_USER", "me@example.com")
    monkeypatch.setenv("SMTP_PASSWORD", "test-app-password")
    monkeypatch.setenv("ALERT_TO", "me@example.com")
    FakeSMTP.sent = []
    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    listings = [sold_by("800.00", 1, "99.5", 1200),   # a deal
                sold_by("859.50", 2, "98.0", 100),    # a deal
                sold_by("940.00", 4, "99.0", 2000)]   # not a deal: score 1.6
    monkeypatch.setattr(requests, "post", lambda *a, **k: FakeResponse(
        {"access_token": "t", "expires_in": 7200}))
    monkeypatch.setattr(requests, "get", lambda *a, **k: FakeResponse(
        {"itemSummaries": list(listings)}))

    run("alert_deals.py")                 # run 1: two new deals, one email
    listings.append(sold_by("850.00", 7, "99.0", 500))
    run("alert_deals.py")                 # run 2: one new deal, one email
    run("alert_deals.py")                 # run 3: nothing new, no email

    assert capsys.readouterr().out.splitlines() == [
        "20.0",  # deal_score.py's own 6.1 example
        "2 deals, 2 new, 1 email sent",
        "3 deals, 1 new, 1 email sent",
        "3 deals, 0 new, 0 email sent",
    ]
    assert len(FakeSMTP.sent) == 2, "a deal already emailed was emailed again"
    (calls1, msg1), (calls2, msg2) = FakeSMTP.sent
    assert calls1 == [("connect", "smtp.example.com", 587), ("starttls",),
                      ("login", "me@example.com", "test-app-password"), ("send",)]
    assert msg1["To"] == "me@example.com"
    assert msg1.get_content().splitlines() == [
        "  16.2    800.00  https://www.ebay.com/itm/1",
        "  10.0    859.50  https://www.ebay.com/itm/2",
    ]
    assert msg2.get_content().splitlines() == [
        "  11.0    850.00  https://www.ebay.com/itm/7",
    ]

    hashes = {h for (h,) in query(repo / "alerted.db", "SELECT hash FROM alerted")}
    assert hashes == {hashlib.sha256(f"v1|99887766{n}|0".encode()).hexdigest() for n in (1, 2, 7)}
    saved = saved_text(repo)
    for n in (1, 2, 4, 7):
        for value in (f"ebay.com/itm/{n}", f"99887766{n}", f"test listing {n}", f"seller{n}"):
            assert value.encode() not in saved, f"eBay data saved: {value}"


def test_failed_email_saves_no_hash(prices_db, repo, run, monkeypatch, capsys):
    """If the email fails, the deal is not marked as sent, so the next run tries again."""
    for name in ("fair_price", "deal_score", "score_listings", "filter_deals"):
        monkeypatch.delitem(sys.modules, name, raising=False)
    add_prices(prices_db, [(0, 950.0), (1, 960.0), (2, 940.0), (3, 2375.0)])
    for key in ("SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD", "ALERT_TO"):
        monkeypatch.setenv(key, "x")
    monkeypatch.setenv("SMTP_PORT", "587")

    class BrokenSMTP(FakeSMTP):
        def login(self, user, password):
            raise smtplib.SMTPAuthenticationError(535, b"bad password")

    monkeypatch.setattr(smtplib, "SMTP", BrokenSMTP)
    monkeypatch.setattr(requests, "post", lambda *a, **k: FakeResponse(
        {"access_token": "t", "expires_in": 7200}))
    monkeypatch.setattr(requests, "get", lambda *a, **k: FakeResponse(
        {"itemSummaries": [sold_by("800.00", 1, "99.5", 1200)]}))

    try:
        run("alert_deals.py")
    except smtplib.SMTPAuthenticationError:
        pass
    else:
        raise AssertionError("a failed login was hidden")
    assert query(repo / "alerted.db", "SELECT hash FROM alerted") == []


def test_import_of_filter_deals_searches_nothing(prices_db, monkeypatch):
    for name in ("fair_price", "deal_score", "score_listings", "filter_deals"):
        monkeypatch.delitem(sys.modules, name, raising=False)
    import filter_deals  # requests.get still raises: no search on import

    assert callable(filter_deals.find_deals)
