"""Lesson 7.8: your call on a deal: buy, watch or skip, saved with today's date.

Run it from the repo folder:
  python log_decision.py sv08.5-161 820 buy "corners sharp"
  python log_decision.py                (prints your log)
decisions.db keeps only your own decision: card id, your price
(what you paid, or the most you would pay), buy, watch or skip,
the date and your note.
Nothing from eBay is saved: no item id, title, link, photo or ask.
"""
import math
import sqlite3
import sys
from datetime import date
from pathlib import Path

DB = Path(__file__).resolve().parent / "decisions.db"
CHOICES = ("buy", "watch", "skip")

SCHEMA = """
CREATE TABLE IF NOT EXISTS decisions (
  card_id   TEXT NOT NULL,
  price_usd REAL NOT NULL,
  decision  TEXT NOT NULL
    CHECK (decision IN ('buy', 'watch', 'skip')),
  decided   TEXT NOT NULL,
  note      TEXT
);
"""

ADD = "INSERT INTO decisions VALUES (?, ?, ?, ?, ?)"
LOG = "SELECT * FROM decisions ORDER BY decided, rowid"
USAGE = "usage: python log_decision.py CARD_ID PRICE buy|watch|skip [NOTE]"


def connect(path: Path = DB) -> sqlite3.Connection:
    """Open decisions.db and create the table on the first run."""
    con = sqlite3.connect(path)
    con.execute(SCHEMA)
    return con


def log_decision(con: sqlite3.Connection, card_id: str, price: float,
                 decision: str, note: str | None = None,
                 day: str | None = None) -> None:
    """Save one decision at your price. Only buy, watch or skip."""
    if decision not in CHOICES:
        raise ValueError(f"decision must be buy, watch or skip, not {decision!r}")
    if not (math.isfinite(price) and price > 0):
        raise ValueError(f"price must be a number above 0, not {price!r}")
    decided = day or date.today().isoformat()
    with con:                                       # one commit per decision
        con.execute(ADD, (card_id, price, decision, decided, note))


def history(con: sqlite3.Connection) -> list[tuple]:
    """Every decision, oldest first."""
    return con.execute(LOG).fetchall()


def tally(con: sqlite3.Connection) -> dict[str, int]:
    """How many times you chose buy, watch and skip."""
    counts = dict.fromkeys(CHOICES, 0)
    for _, _, decision, _, _ in history(con):
        counts[decision] += 1
    return counts


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) not in (0, 3, 4):
        sys.exit(USAGE)
    con = connect()
    if args:
        card_id, price, decision, *note = args
        if not card_id.strip():                     # no card id
            con.close()
            sys.exit(USAGE)
        try:
            log_decision(con, card_id, float(price), decision,
                         note[0] if note else None)
        except ValueError:                          # bad call or price
            con.close()
            sys.exit(USAGE)
    for card_id, price, decision, decided, note in history(con):
        line = f"{decided}  {decision:5}  {card_id:12} {price:8.2f}  {note or ''}"
        print(line.rstrip())
    counts = tally(con)
    print(", ".join(f"{n} {choice}" for choice, n in counts.items()))
    con.close()
