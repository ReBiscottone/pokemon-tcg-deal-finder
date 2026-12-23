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

SET_ID = "23821"  # Prismatic Evolutions: tcgPlayerNumericId from /sets
PAGE = 90  # cards (= credits) per day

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


def main(db_path=HERE / "prices.db"):
    load_dotenv(HERE / ".env")
    key = os.environ["POKEMONPRICETRACKER_API_KEY"]
    con = sqlite3.connect(db_path)
    con.execute("PRAGMA foreign_keys = ON")
    con.execute(
        "CREATE TABLE IF NOT EXISTS progress ("
        "set_id TEXT PRIMARY KEY, next_offset INTEGER NOT NULL, last_run TEXT NOT NULL)"
    )

    row = con.execute(
        "SELECT next_offset, last_run = date('now') FROM progress WHERE set_id = ?", (SET_ID,)
    ).fetchone()
    offset, ran_today = row or (0, 0)
    if ran_today:
        raise SystemExit("Already ran today: 0 credits spent.")

    r = requests.get(
        "https://www.pokemonpricetracker.com/api/v2/cards",
        headers={"Authorization": f"Bearer {key}"},
        params={"setId": SET_ID, "limit": PAGE, "offset": offset,
                "sortBy": "cardNumber", "sortOrder": "desc"},
        timeout=60,
    )
    r.raise_for_status()
    body = r.json()
    cards = body["data"]
    prices = [(c["prices"]["market"], c["tcgPlayerId"]) for c in cards
              if c["prices"]["market"] is not None]
    next_offset = offset + len(cards) if body["metadata"]["hasMore"] else 0  # 0: start again

    with con:  # one transaction: cards, prices and progress together, or nothing
        con.executemany(ADD_CARD, [(c["tcgPlayerId"], c["name"], c["setName"], c["cardNumber"],
                                    c["tcgPlayerId"]) for c in cards])
        con.executemany(SAVE_PRICE, prices)
        con.execute(SAVE_PROGRESS, (SET_ID, next_offset))
    con.close()
    print(f"saved {len(prices)} prices, next page starts at {next_offset}, "
          f"credits left {r.headers['X-RateLimit-Daily-Remaining']}")


if __name__ == "__main__":
    main()
