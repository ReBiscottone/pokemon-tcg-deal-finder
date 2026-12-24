"""Lesson 7.1: a fair price for one card, from the prices you saved in prices.db.

Run it from the repo folder: python fair_price.py
Other scripts can import fair_price() without printing anything.
"""
import sqlite3
import statistics

CARD = "sv08.5-161"  # Umbreon ex, Prismatic Evolutions
DAYS = 30

RECENT = """
SELECT price_usd FROM prices
WHERE card_id = ?
  AND price_date > date('now', ?)
"""


def recent_prices(card_id, days=DAYS):
    con = sqlite3.connect("prices.db")
    rows = con.execute(RECENT, (card_id, f"-{days} day"))
    prices = [price for (price,) in rows]
    con.close()
    if not prices:
        raise SystemExit(f"No prices for {card_id}.")
    return prices


def fair_price(card_id, days=DAYS):
    return statistics.median(recent_prices(card_id, days))


if __name__ == "__main__":
    prices = recent_prices(CARD)
    print(f"{len(prices)} prices in the last {DAYS} days")
    print(f"mean:   {statistics.mean(prices):.2f}")
    print(f"median: {statistics.median(prices):.2f}")
