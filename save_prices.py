"""Lesson 6.5: save today's price for every card that has a tcgplayer_id."""
import os
import sqlite3
from pathlib import Path

from dotenv import load_dotenv

from cache import card  # lesson 6.4: cached PokemonPriceTracker lookup

HERE = Path(__file__).resolve().parent

SAVE = """
INSERT INTO prices (card_id, price_date, price_usd)
VALUES (?, date('now'), ?)
ON CONFLICT (card_id, price_date) DO UPDATE SET price_usd = excluded.price_usd
"""


def main(db_path=HERE / "prices.db"):
    load_dotenv(HERE / ".env")
    key = os.environ["POKEMONPRICETRACKER_API_KEY"]
    con = sqlite3.connect(db_path)
    con.execute("PRAGMA foreign_keys = ON")  # off by default, so set it on every connection

    todo = con.execute(
        "SELECT card_id, tcgplayer_id FROM cards WHERE tcgplayer_id IS NOT NULL"
    ).fetchall()

    rows = []
    for card_id, tcg_id in todo:
        market = card(tcg_id, key)["prices"]["market"]
        if market is not None:  # a card can come back without a price
            rows.append((card_id, market))

    with con:  # one transaction: all rows or none, committed at the end
        con.executemany(SAVE, rows)
    con.close()
    print(f"saved {len(rows)} prices")


if __name__ == "__main__":
    main()
