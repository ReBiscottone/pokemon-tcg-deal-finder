"""Lesson 5.4: create prices.db with two tables and four example cards, then print the join.

Run once, from the repo folder: python setup.py
"""
SCHEMA = """
CREATE TABLE cards (
  card_id  TEXT PRIMARY KEY,
  name     TEXT NOT NULL,
  set_name TEXT NOT NULL,
  number   TEXT NOT NULL
);

CREATE TABLE prices (
  card_id    TEXT NOT NULL,
  price_date TEXT NOT NULL,
  price_usd  REAL NOT NULL,
  PRIMARY KEY (card_id, price_date),
  FOREIGN KEY (card_id)
    REFERENCES cards (card_id)
);
"""

CARDS = [
    ("sv08.5-161", "Umbreon ex", "Prismatic Evolutions", "161"),
    ("sv08-238", "Pikachu ex", "Surging Sparks", "238"),
    ("sv08-219", "Pikachu ex", "Surging Sparks", "219"),
    ("sv08-057", "Pikachu ex", "Surging Sparks", "057"),
]

PRICES = [
    ("sv08.5-161", "2026-12-23", 925.17),
    ("sv08-238", "2026-12-23", 205.89),
    ("sv08-219", "2026-12-23", 20.23),
    ("sv08-057", "2026-12-23", 4.99),
]

ADD_CARD = "INSERT INTO cards VALUES (?, ?, ?, ?)"
ADD_PRICE = "INSERT INTO prices VALUES (?, ?, ?)"

JOIN = """
SELECT c.name, c.number, p.price_usd
FROM prices AS p
JOIN cards AS c ON c.card_id = p.card_id
WHERE p.price_date = '2026-12-23'
ORDER BY p.price_usd DESC;
"""

import sqlite3
con = sqlite3.connect("prices.db")
con.execute("PRAGMA foreign_keys = ON")
con.executescript(SCHEMA)
con.executemany(ADD_CARD, CARDS)
con.executemany(ADD_PRICE, PRICES)
con.commit()
for row in con.execute(JOIN):
    print(row)
