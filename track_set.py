"""Lesson 6.6: price one page of a whole set each day, and start the set again at the end.

Prismatic Evolutions has 347 priced cards. With 90 cards a day, every card gets a price
once every 4 days, and 10 of the 100 free daily credits stay free for your own lookups.
"""
import os
import sqlite3
from pathlib import Path

import requests
from dotenv import load_dotenv

HERE = Path(__file__).resolve().parent  # cron and Task Scheduler start in another folder
load_dotenv(HERE / ".env")

SET_ID = "23821"  # Prismatic Evolutions: tcgPlayerNumericId from /sets
URL = "https://www.pokemonpricetracker.com/api/v2/cards"
AUTH = {"Authorization": f"Bearer {os.environ['POKEMONPRICETRACKER_API_KEY']}"}

ADD_CARD = """
INSERT INTO cards (card_id, name, set_name, number, tcgplayer_id)
VALUES (?, ?, ?, ?, ?)
ON CONFLICT (tcgplayer_id) DO NOTHING
"""
SAVE_PRICE = """
INSERT INTO prices (card_id, price_date, price_usd)
SELECT card_id, date('now'), ? FROM cards WHERE tcgplayer_id = ?
ON CONFLICT (card_id, price_date) DO UPDATE SET price_usd = excluded.price_usd
"""
SAVE_PROGRESS = """
INSERT INTO progress (set_id, next_offset, last_run) VALUES (?, ?, date('now'))
ON CONFLICT (set_id) DO UPDATE
SET next_offset = excluded.next_offset, last_run = excluded.last_run
"""

con = sqlite3.connect(HERE / "prices.db")
con.execute("PRAGMA foreign_keys = ON")
con.execute(
    "CREATE TABLE IF NOT EXISTS progress ("
    "set_id TEXT PRIMARY KEY, next_offset INTEGER NOT NULL, last_run TEXT NOT NULL)"
)


def priced(cards):
    """The cards that came back with a market price."""
    return [c for c in cards if c["prices"]["market"] is not None]


def progress(con):
    """The saved offset, and 1 if today's page is already saved."""
    row = con.execute(
        "SELECT next_offset, last_run = date('now') FROM progress WHERE set_id = ?", (SET_ID,)
    ).fetchone()
    return row or (0, 0)


def save_page(con, cards, next_offset):
    """Save new cards, today's prices and the next offset. The caller commits."""
    con.executemany(ADD_CARD, [(c["tcgPlayerId"], c["name"], c["setName"], c["cardNumber"],
                                c["tcgPlayerId"]) for c in cards])
    con.executemany(SAVE_PRICE, [(c["prices"]["market"], c["tcgPlayerId"]) for c in priced(cards)])
    con.execute(SAVE_PROGRESS, (SET_ID, next_offset))


offset, ran_today = progress(con)
if ran_today:
    raise SystemExit("Already ran today: 0 credits spent.")

r = requests.get(URL, headers=AUTH, timeout=60, params={
    "setId": "23821", "limit": 90, "offset": offset,
    "sortBy": "cardNumber", "sortOrder": "desc"})
r.raise_for_status()  # a failed call saves nothing
page = r.json()
more = page["metadata"]["hasMore"]
next_offset = offset + len(page["data"]) if more else 0

with con:  # cards, prices, progress: one commit
    save_page(con, page["data"], next_offset)

print(f"saved {len(priced(page['data']))} prices, next page starts at {next_offset}, "
      f"credits left {r.headers['X-RateLimit-Daily-Remaining']}")
con.close()
