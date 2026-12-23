"""Lesson 6.4: cached PokemonPriceTracker lookups, and the eBay token kept in memory.

PokemonPriceTracker answers are saved in cache.db for 20 hours, so a second run costs 0 credits.
eBay answers are never saved: the eBay licence allows only short-lived copies.
"""
import json
import os
import sqlite3
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

PPT_URL = "https://www.pokemonpricetracker.com/api/v2/cards"
OAUTH_URL = "https://api.ebay.com/identity/v1/oauth2/token"
SEARCH_URL = "https://api.ebay.com/buy/browse/v1/item_summary/search"

db = sqlite3.connect(Path(__file__).resolve().parent / "cache.db")
db.execute("CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, saved REAL, body TEXT)")

TTL = 20 * 3600     # 20 hours, in seconds


def cached(key, fetch):
    row = db.execute(
        "SELECT saved, body FROM cache WHERE key = ?", (key,)
    ).fetchone()
    if row and time.time() - row[0] < TTL:
        return json.loads(row[1])        # hit: 0 credits
    data = fetch()                       # miss: 1 credit
    db.execute("INSERT OR REPLACE INTO cache VALUES (?, ?, ?)",
               (key, time.time(), json.dumps(data)))
    db.commit()
    return data


def ppt_get(tcg_id, api_key):
    def call():
        return requests.get(PPT_URL, params={"tcgPlayerId": tcg_id}, timeout=30,
                            headers={"Authorization": f"Bearer {api_key}"})

    r = call()
    if r.status_code == 429:
        if r.json().get("limitType") == "daily":  # back at 00:00 UTC
            raise SystemExit("Daily credits used up. Try again after 00:00 UTC.")
        time.sleep(int(r.headers["Retry-After"]))  # per-minute: wait, try once more
        r = call()
    r.raise_for_status()
    return r.json()["data"]


def card(tcg_id, api_key):
    return cached(f"ppt:{tcg_id}", lambda: ppt_get(tcg_id, api_key))


def request_token():
    """The token call from lesson 6.2 (ebay_token.py), as a function."""
    r = requests.post(
        OAUTH_URL,
        auth=(os.environ["EBAY_CLIENT_ID"],
              os.environ["EBAY_CLIENT_SECRET"]),
        data={"grant_type": "client_credentials",
              "scope": "https://api.ebay.com/oauth/api_scope"},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


_token, _expires_at = None, 0.0     # memory only


def ebay_token(force=False):        # True after a 401
    global _token, _expires_at
    if _token and not force and time.time() < _expires_at:
        return _token                # still valid: no request
    body = request_token()           # the call from lesson 6.2
    _token = body["access_token"]
    _expires_at = time.time() + body["expires_in"] - 300
    return _token                    # expires 5 minutes early


def ebay_search(params):
    """One eBay search. The answer is returned, never saved."""
    for retry in (False, True):  # 401 = dead token: one new token, one retry
        r = requests.get(SEARCH_URL, params=params, timeout=30, headers={
            "Authorization": f"Bearer {ebay_token(force=retry)}",
            "X-EBAY-C-MARKETPLACE-ID": "EBAY_US"})
        if r.status_code != 401:
            break
    r.raise_for_status()
    return r.json()


# Run it twice: python cache.py. The second run costs 0 credits.
if __name__ == "__main__":
    load_dotenv()                     # reads your .env
    key = os.environ["POKEMONPRICETRACKER_API_KEY"]
    tcg_id = "42382"                  # Charizard

    row = db.execute(
        "SELECT saved FROM cache WHERE key = ?", (f"ppt:{tcg_id}",)
    ).fetchone()
    if row and time.time() - row[0] < TTL:
        print("From cache.db: 0 credits")
    else:
        print("From the API: 1 credit")

    data = card(tcg_id, key)
    print(data["name"])
    print("market:", data["prices"]["market"])
