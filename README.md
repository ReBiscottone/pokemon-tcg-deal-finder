# Pokémon TCG deal finder

This repository holds the code from section 6 of the course "Pokémon TCG Trading Mastery with AI". With this code, you build a database of daily card prices and search live eBay listings.

## Set up

1. Install Python 3.11 or newer.
2. Create a virtual environment and install the packages:

   ```bash
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   ```

   On Windows, use `.venv\Scripts\pip` instead.
3. Copy `.env.example` to `.env` and add your own keys. Git ignores `.env`, so your keys stay on your computer.
4. Create the database (lessons 5.4 and 6.5):

   ```bash
   sqlite3 prices.db < setup_db.sql
   sqlite3 prices.db < add_ids.sql
   ```

## Scripts

| Lesson | Script | What it does |
|---|---|---|
| 6.2, 6.3 | `search_ebay.py` | Prints five live eBay listings. |
| 6.4 | `cache.py` | Saves PokemonPriceTracker answers for 20 hours, so a second run costs 0 credits. |
| 6.5 | `save_prices.py` | Saves today's price for your four cards. |
| 6.6 | `track_set.py` | Saves the prices of 90 Prismatic Evolutions cards a day. After 4 days, every card in the set has a price. |

Schedule only `track_set.py` to run every day. A daily run of `save_prices.py` asks for every card in the set and uses up your daily credits.

## Tests

The tests use fake API answers, so the tests need no keys and spend no credits.

```bash
.venv/bin/pytest
```
