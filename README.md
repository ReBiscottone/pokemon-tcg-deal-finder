# Pokémon TCG deal finder

This repository holds the code from sections 5 and 6 of the course "Pokémon TCG Trading Mastery with AI". With this code, you build a database of daily card prices and search live eBay listings.

## Set up

Either clone this repo and run the files, or start in an empty folder and give Claude Code the prompts from the lessons. Step 2 needs the clone. If you use only the prompts, install `requests` and `python-dotenv` in step 2 instead.

1. Install Python 3.11 or newer.
2. Create a virtual environment and install the packages:

   ```bash
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   ```

   On Windows, use `.venv\Scripts\pip` instead.
3. Activate the virtual environment:

   ```bash
   source .venv/bin/activate
   ```

   On Windows, use `.venv\Scripts\activate` instead. When you open a new terminal, activate the virtual environment again. Then run every script with `python`.
4. Copy `.env.example` to `.env` and add your own keys. Git ignores `.env`, so your keys stay on your computer.
5. Create the database (lesson 5.4):

   ```bash
   python setup.py
   ```

6. When lesson 6.5 tells you to, add the TCGplayer ids:

   ```bash
   python setup_ids.py
   ```

Run each script from the repo folder.

## Scripts

| Lesson | Script | What it does |
|---|---|---|
| 5.4 | `setup.py` | Creates `prices.db` with four cards and their prices. |
| 6.1 | `deal_score.py` | Prints the deal score for a fair price of 210 and an ask of 168. |
| 6.2 | `ebay_token.py` | Gets an eBay token and prints how long the token lasts. |
| 6.3 | `fetch_card.py` | Prints the market price of one card and the credits that you have left. |
| 6.3 | `ebay_search.py` | Prints five live eBay listings. |
| 6.4 | `cache.py` | Saves PokemonPriceTracker answers for 20 hours and keeps the eBay token in memory. Run `cache.py` twice: the second run costs 0 credits. |
| 6.5 | `setup_ids.py` | Adds the TCGplayer ids to your four cards. Run `setup_ids.py` only once. |
| 6.5 | `save_prices.py` | Saves today's price for your four cards. |
| 6.6 | `track_set.py` | Saves the prices of 90 Prismatic Evolutions cards a day. After 4 days, every card in the set has a price. |

After `track_set.py` runs, a daily run of `save_prices.py` asks for every card in the set and uses up your daily credits. Schedule only `track_set.py`.

## Tests

The tests use fake API answers, so the tests need no keys and spend no credits.

```bash
.venv/bin/pytest
```
