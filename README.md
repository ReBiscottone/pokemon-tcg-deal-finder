# Pokémon TCG deal finder

This repository holds the code from sections 5, 6 and 7 of the course "Pokémon TCG Trading Mastery with AI". With this code, you build a database of daily card prices, search live eBay listings and find deals.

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
| 7.1 | `fair_price.py` | Prints the mean and the median of one card's saved prices over the last 30 days. The median is the fair price. `fair_price.py` saves nothing. |
| 7.2 | `score_listings.py` | Scores up to 20 live eBay listings of Umbreon ex 161/131 against the fair price from `fair_price.py` and prints them, best deal first. Needs your eBay key. Nothing from eBay is saved. Other scripts can import `scored_listings()` without a search. |
| 7.3 | `filter_deals.py` | Keeps only the scored listings with a deal score of 10 or more (`MIN_SCORE`), at or under your budget (`MAX_PRICE`), ungraded, from sellers with at least 98% positive feedback and a feedback score of 100. eBay filters price and condition in the search; Python checks the score and the seller. Needs your eBay key. Nothing from eBay is saved. Other scripts can import `find_deals()` without a search. |
| 7.4 | `alert_deals.py` | Runs the filters from `filter_deals.py` and emails you one message with the new deals: score, price and eBay link. Each deal is emailed only once. `alerted.db` keeps only a SHA-256 hash of each emailed eBay item id, never the id, title or link. Needs your eBay key and the email settings in `.env`. |
| 7.5 | `check_condition.py` | Runs the filters from `filter_deals.py` and asks one vision model on OpenRouter for a second opinion on each deal's condition, from the eBay photos: a guess on TCGplayer's scale (Near Mint to Damaged), a confidence from 0 to 1 and the flaws it sees. If the answer is not valid JSON on that scale, it prints `unsure`. A guess, not a grade. The photo links go only into the request. Nothing from eBay is saved. Needs your eBay key, `OPENROUTER_API_KEY` and `CONDITION_MODEL` in `.env`. |
| 7.6 | `ask_models.py` | Sends the same photos and prompt as `check_condition.py` to every model in `CONDITION_MODELS` and combines the answers: the condition most models agree on, the median confidence of those models, and every flaw any model saw. It prints each model's vote too. A tie, or fewer than 2 valid answers, gives `unsure`. A failed request counts as `unsure`, but a missing or rejected key (HTTP 401 or 403) stops the run. The photo links go only into the requests. Nothing from eBay is saved. Needs your eBay key, `OPENROUTER_API_KEY` and `CONDITION_MODELS` in `.env`. |
| 7.8 | `log_decision.py` | Saves your call on a deal, `buy`, `watch` or `skip`, with the card id, your price (what you paid, or the most you would pay), today's date and an optional note, then prints your log and how many times you chose each. `decisions.db` keeps only your own decision. Nothing from eBay is saved. Needs no key. |

After `track_set.py` runs, a daily run of `save_prices.py` asks for every card in the set and uses up your daily credits. Of the price scripts, schedule only `track_set.py`.

## Deal alerts (lesson 7.4)

`alert_deals.py` sends email over SMTP with STARTTLS on port 587. Fill in the `SMTP_` lines and `ALERT_TO` in `.env`. With Gmail, use `smtp.gmail.com` and an app password, not your normal password: turn on 2-Step Verification, then create the app password at https://myaccount.google.com/apppasswords (Google's help: https://support.google.com/accounts/answer/185833).

To check every 15 minutes on macOS or Linux, add one line with `crontab -e` (use your own full paths):

```text
*/15 * * * * cd /full/path/to/pokemon-tcg-deal-finder && .venv/bin/python alert_deals.py >> alert.log 2>&1
```

That is 96 eBay searches a day, well under the free 5,000 a day. On Windows, use Task Scheduler: `schtasks /create /sc minute /mo 15 /tn "Deal alerts" /tr "cmd /c cd /d <your repo folder> && .venv\Scripts\python.exe alert_deals.py >> alert.log 2>&1"`. The `cd /d` moves into the repo first, so the script finds `prices.db`.

## Condition check (lesson 7.5)

`check_condition.py` sends the prompt and up to 6 photo links of each deal to OpenRouter's chat completions endpoint, `https://openrouter.ai/api/v1/chat/completions`, as `image_url` content parts. Create a key on https://openrouter.ai and put it in `OPENROUTER_API_KEY`. `CONDITION_MODEL` names the model; any OpenRouter model that takes image input works (see https://openrouter.ai/models). The request asks OpenRouter to use only providers that do not collect your data (`"provider": {"data_collection": "deny"}`).

## Several models (lesson 7.6)

`ask_models.py` sends one request per model in `CONDITION_MODELS` (comma-separated OpenRouter model ids), each with `"provider": {"data_collection": "deny"}`. Pick models from different companies that take image input (see https://openrouter.ai/models). The pure function `combine()` holds the voting rules, so you can test it without a key.

## Decision log (lesson 7.8)

Log each deal you look at, in the format `CARD_ID PRICE buy|watch|skip [NOTE]`:

```bash
python log_decision.py sv08.5-161 820 buy "corners sharp"
```

Run `python log_decision.py` with no arguments to print the log. The price is your own number: what you paid, or the most you would pay. Do not copy the eBay ask, item id, title or link into the log: the course saves nothing from eBay.

## Personal use

The scripts help you decide what to buy. Keep the scores and the eBay listings to yourself. eBay's API License Agreement (section 9.5) does not allow you to combine eBay data with other price data to suggest prices to other people.

## Tests

The tests use fake API answers, so the tests need no keys and spend no credits.

```bash
.venv/bin/pytest
```
