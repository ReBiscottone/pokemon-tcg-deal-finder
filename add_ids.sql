-- Lesson 6.5: link each card to its TCGplayer id. Run once, after setup_db.sql:
-- sqlite3 prices.db < add_ids.sql
-- A second run fails at the ALTER with "duplicate column name".
ALTER TABLE cards ADD COLUMN tcgplayer_id TEXT;
UPDATE cards SET tcgplayer_id = '610516' WHERE card_id = 'sv08.5-161';
UPDATE cards SET tcgplayer_id = '590027' WHERE card_id = 'sv08-238';
UPDATE cards SET tcgplayer_id = '590026' WHERE card_id = 'sv08-219';
UPDATE cards SET tcgplayer_id = '590025' WHERE card_id = 'sv08-057';
CREATE UNIQUE INDEX idx_cards_tcgplayer_id ON cards (tcgplayer_id);
-- The example prices from lesson 5.4 come from another source. Start the history clean.
DELETE FROM prices;
