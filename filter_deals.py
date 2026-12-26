"""Lesson 7.3: keep only real deals inside your budget, ungraded, from sellers you trust.

Run it from the repo folder: python filter_deals.py
eBay filters price and condition in the search. Python checks the score and the seller.
It prints only. Nothing from eBay is saved.
Other scripts can import find_deals() without a search (lesson 7.4).
"""
from dotenv import load_dotenv

from cache import ebay_search                       # 6.4: never saved
from fair_price import CARD, fair_price             # 7.1: the median
from score_listings import SEARCH, scored_listings  # 7.2

MAX_PRICE = 1000      # your budget, in US dollars
MIN_SCORE = 10        # a deal: at least 10% under the fair price
MIN_PERCENT = 98.0    # seller's positive feedback, in percent
MIN_FEEDBACK = 100    # seller's feedback score

FILTER = (SEARCH["filter"]                          # 7.2: ungraded
          + f",price:[..{MAX_PRICE}],priceCurrency:USD")


def trusted(item):
    """eBay cannot filter on feedback, so Python checks the seller."""
    seller = item.get("seller", {})
    percent = float(seller.get("feedbackPercentage", 0))  # sent as text
    feedback = seller.get("feedbackScore", 0)
    return percent >= MIN_PERCENT and feedback >= MIN_FEEDBACK


def find_deals():
    """Search once. Return the fair price, every scored listing and the deals."""
    fair = fair_price(CARD)
    found = ebay_search({**SEARCH, "filter": FILTER})
    scored = scored_listings(found, fair)
    kept = [row for row in scored                   # row: (score, ask, item)
            if row[0] >= MIN_SCORE and trusted(row[2])]
    return fair, scored, kept


if __name__ == "__main__":
    load_dotenv()                                   # reads your .env
    fair, scored, kept = find_deals()
    print(f"fair price: {fair:.2f}")
    print(f"{len(kept)} of {len(scored)} listings pass")
    for score, ask, item in kept:
        print(f"{score:6.1f}  {ask:8.2f}  {item['itemWebUrl']}")
