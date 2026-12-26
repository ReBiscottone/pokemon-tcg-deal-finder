"""Lesson 7.1: the fair price is the median of the last 30 days, so one odd price barely moves it."""
import sqlite3
import sys

import pytest


def add_prices(path, days_ago_and_price):
    """Save Umbreon ex prices, each dated a number of days before today (UTC)."""
    con = sqlite3.connect(path)
    with con:
        con.executemany(
            "INSERT INTO prices VALUES ('sv08.5-161', date('now', ?), ?)",
            [(f"-{days} day", price) for days, price in days_ago_and_price],
        )
    con.close()


def test_median_ignores_one_odd_price(prices_db, run, capsys):
    add_prices(prices_db, [(0, 950.0), (1, 960.0), (2, 940.0), (3, 2375.0)])
    run("fair_price.py")
    assert capsys.readouterr().out.splitlines() == [
        "4 prices in the last 30 days",
        "mean:   1306.25",
        "median: 955.00",
    ]


def test_prices_older_than_30_days_are_left_out(prices_db, run, capsys):
    add_prices(prices_db, [(0, 950.0), (29, 960.0), (30, 5000.0), (90, 5000.0)])
    run("fair_price.py")
    assert capsys.readouterr().out.splitlines()[0] == "2 prices in the last 30 days"


def test_no_prices_stops_with_a_message(prices_db, run):
    with pytest.raises(SystemExit, match=r"No prices for sv08\.5-161\."):
        run("fair_price.py")


def test_import_prints_nothing_and_returns_the_median(prices_db, repo, monkeypatch, capsys):
    monkeypatch.delitem(sys.modules, "fair_price", raising=False)
    add_prices(prices_db, [(0, 950.0), (1, 960.0), (2, 940.0), (3, 2375.0)])
    from fair_price import fair_price
    assert fair_price("sv08.5-161") == 955.0
    assert capsys.readouterr().out == ""
