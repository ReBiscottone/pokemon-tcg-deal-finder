"""Lesson 6.5: save today's price for every card that has a tcgplayer_id.

Run it from the repo folder: python save_prices.py
"""
import os
import sqlite3

from dotenv import load_dotenv

from cache import card  # lesson 6.4: cached PokemonPriceTracker lookup

load_dotenv()
KEY = os.environ["POKEMONPRICETRACKER_API_KEY"]

SAVE = """
INSERT INTO prices
  (card_id, price_date, price_usd)
VALUES (?, date('now'), ?)
ON CONFLICT (card_id, price_date)
DO UPDATE SET
  price_usd = excluded.price_usd;
"""

TODO = "SELECT card_id, tcgplayer_id FROM cards WHERE tcgplayer_id IS NOT NULL"

con = sqlite3.connect("prices.db")
con.execute("PRAGMA foreign_keys = ON")
todo = con.execute(TODO).fetchall()

rows = []
for card_id, tcg_id in todo:
    price = card(tcg_id, KEY)["prices"]["market"]
    if price is not None:  # skip missing prices
        rows.append((card_id, price))

with con:  # one commit, at the end
    con.executemany(SAVE, rows)
print(f"saved {len(rows)} prices")
con.close()
