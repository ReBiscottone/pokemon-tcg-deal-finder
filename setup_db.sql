-- Lesson 5.4: create prices.db with two tables and four example cards.
-- Run once: sqlite3 prices.db < setup_db.sql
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
  FOREIGN KEY (card_id) REFERENCES cards (card_id)
);

INSERT INTO cards VALUES ('sv08.5-161', 'Umbreon ex', 'Prismatic Evolutions', '161');
INSERT INTO cards VALUES ('sv08-238',   'Pikachu ex', 'Surging Sparks',       '238');
INSERT INTO cards VALUES ('sv08-219',   'Pikachu ex', 'Surging Sparks',       '219');
INSERT INTO cards VALUES ('sv08-057',   'Pikachu ex', 'Surging Sparks',       '057');

INSERT INTO prices VALUES ('sv08.5-161', '2026-12-23', 925.17);
INSERT INTO prices VALUES ('sv08-238',   '2026-12-23', 205.89);
INSERT INTO prices VALUES ('sv08-219',   '2026-12-23',  20.23);
INSERT INTO prices VALUES ('sv08-057',   '2026-12-23',   4.99);
