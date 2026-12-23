import os, requests
from dotenv import load_dotenv

load_dotenv()                     # reads your .env
r = requests.post(
    "https://api.ebay.com/identity/v1/oauth2/token",
    auth=(os.environ["EBAY_CLIENT_ID"],
          os.environ["EBAY_CLIENT_SECRET"]),
    data={"grant_type": "client_credentials",
          "scope": "https://api.ebay.com/oauth/api_scope"},
)
token = r.json()["access_token"]

# token comes from lesson 6.2
r = requests.get(
    "https://api.ebay.com/buy/browse/v1/item_summary/search",
    headers={"Authorization": f"Bearer {token}",
             "X-EBAY-C-MARKETPLACE-ID": "EBAY_US"},
    params={"q": "charizard base set 4/102",
            "category_ids": "183454",
            "filter": "conditionIds:{4000}",
            "limit": 5},
    timeout=30,
)
r.raise_for_status()
for item in r.json().get("itemSummaries", []):
    print(item["price"]["value"], item["condition"])
    print(item["itemWebUrl"])
