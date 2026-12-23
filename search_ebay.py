"""Lessons 6.2 and 6.3: get an eBay token and print five live listings. Nothing is saved."""
import os
from pathlib import Path

from dotenv import load_dotenv

from cache import ebay_search

load_dotenv(Path(__file__).resolve().parent / ".env")

if __name__ == "__main__":
    page = ebay_search({"q": "charizard base set 4/102", "category_ids": "183454",
                        "filter": "conditionIds:{4000}", "limit": 5},
                       os.environ["EBAY_CLIENT_ID"], os.environ["EBAY_CLIENT_SECRET"])
    for item in page.get("itemSummaries", []):
        print(item["price"]["value"], item["condition"])
        print(item["itemWebUrl"])
