"""Lesson 7.8: log your own buy, watch or skip decision, and nothing from eBay."""
import sys

import pytest

from conftest import query


@pytest.fixture
def log(repo, monkeypatch):
    """The repo copy of log_decision.py, imported fresh."""
    monkeypatch.delitem(sys.modules, "log_decision", raising=False)
    import log_decision
    return log_decision


def test_import_prints_nothing_and_creates_no_db(log, repo, capsys):
    assert capsys.readouterr().out == ""
    assert not (repo / "decisions.db").exists()


def test_log_history_and_tally(log, repo):
    con = log.connect()
    log.log_decision(con, "sv08.5-161", 820.0, "buy", "corners sharp", day="2026-12-24")
    log.log_decision(con, "sv08-238", 180.0, "watch", day="2026-12-24")
    log.log_decision(con, "sv08-219", 19.5, "skip", "condition unsure", day="2026-12-23")

    assert log.history(con) == [
        ("sv08-219", 19.5, "skip", "2026-12-23", "condition unsure"),
        ("sv08.5-161", 820.0, "buy", "2026-12-24", "corners sharp"),
        ("sv08-238", 180.0, "watch", "2026-12-24", None),
    ]
    assert log.tally(con) == {"buy": 1, "watch": 1, "skip": 1}
    con.close()


def test_default_day_is_today(log):
    from datetime import date

    con = log.connect()
    log.log_decision(con, "sv08.5-161", 820.0, "watch")
    assert log.history(con)[0][3] == date.today().isoformat()
    con.close()


def test_only_buy_watch_or_skip(log):
    con = log.connect()
    with pytest.raises(ValueError):
        log.log_decision(con, "sv08.5-161", 820.0, "maybe")
    with pytest.raises(Exception):          # the CHECK also guards the table
        con.execute("INSERT INTO decisions VALUES ('x', 1.0, 'maybe', '2026-12-24', NULL)")
    assert log.history(con) == []
    con.close()


def test_table_holds_only_your_own_decision(log, repo):
    log.connect().close()
    columns = [row[1] for row in query(repo / "decisions.db", "PRAGMA table_info(decisions)")]
    assert columns == ["card_id", "price_usd", "decision", "decided", "note"]


def test_script_logs_and_prints(run, repo, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["log_decision.py", "sv08.5-161", "820", "buy",
                                      "corners sharp"])
    run("log_decision.py")
    monkeypatch.setattr(sys, "argv", ["log_decision.py", "sv08-238", "180", "watch"])
    run("log_decision.py")

    out = capsys.readouterr().out.splitlines()
    assert out[-1] == "1 buy, 1 watch, 0 skip"
    assert out[-3].endswith("  buy    sv08.5-161     820.00  corners sharp")
    assert out[-2].endswith("  watch  sv08-238       180.00")
    assert len(query(repo / "decisions.db", "SELECT * FROM decisions")) == 2


def test_script_with_wrong_arguments_stops(run, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["log_decision.py", "sv08.5-161"])
    with pytest.raises(SystemExit) as stop:
        run("log_decision.py")
    assert "usage" in str(stop.value)


@pytest.mark.parametrize("price", [0.0, -5.0, float("nan"), float("inf")])
def test_price_must_be_above_zero(log, price):
    con = log.connect()
    with pytest.raises(ValueError):
        log.log_decision(con, "sv08.5-161", price, "buy")
    assert log.history(con) == []
    con.close()


@pytest.mark.parametrize("card_id, price, decision", [
    ("sv08.5-161", "820", "maybe"), ("sv08.5-161", "abc", "buy"), ("sv08.5-161", "0", "buy"),
    ("sv08.5-161", "nan", "watch"), ("sv08.5-161", "inf", "skip"), (" ", "820", "buy"),
])
def test_script_with_bad_call_or_price_prints_usage(run, repo, monkeypatch, card_id, price, decision):
    monkeypatch.setattr(sys, "argv", ["log_decision.py", card_id, price, decision])
    with pytest.raises(SystemExit) as stop:
        run("log_decision.py")
    assert str(stop.value) == "usage: python log_decision.py CARD_ID PRICE buy|watch|skip [NOTE]"
    assert query(repo / "decisions.db", "SELECT * FROM decisions") == []
