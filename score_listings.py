"""Lesson 7.2: score live eBay listings against the fair price, best deal first.

Run it from the repo folder: python score_listings.py
It prints only. Nothing from eBay is saved: we keep only our own prices.
Other scripts can import scored_listings() without a search (lesson 7.3).
"""
from dotenv import load_dotenv

from cache import ebay_search           # 6.4: eBay answer, never saved
from deal_score import deal_score       # 6.1: prints 20.0
from fair_price import CARD, fair_price  # 7.1: median of prices.db

SEARCH = {"q": "umbreon ex 161/131",
          "category_ids": "183454",
          "filter": "conditionIds:{4000}",
          "limit": 20}


def scored_listings(found, fair):
    """Every listing as (score, ask, item), best deal first."""
    scored = []
    for item in found.get("itemSummaries", []):
        ask = float(item["price"]["value"])
        score = deal_score(fair, ask)
        scored.append((score, ask, item))
    scored.sort(key=lambda row: row[0], reverse=True)  # best deal first
    return scored


if __name__ == "__main__":
    load_dotenv()                       # reads your .env
    fair = fair_price(CARD)
    found = ebay_search(SEARCH)
    print(f"fair price: {fair:.2f}")
    for score, ask, item in scored_listings(found, fair):
        print(f"{score:6.1f}  {ask:8.2f}  {item['itemWebUrl']}")
