import os, requests
from dotenv import load_dotenv

load_dotenv()
key = os.environ["POKEMONPRICETRACKER_API_KEY"]
r = requests.get(
    "https://www.pokemonpricetracker.com/api/v2/cards",
    headers={"Authorization": f"Bearer {key}"},
    params={"search": "charizard base set", "limit": 1},
    timeout=30,
)
r.raise_for_status()
card = r.json()["data"][0]
print(card["name"], card["setName"], card["cardNumber"])
print("market:", card["prices"]["market"])
print("left:", r.headers["X-RateLimit-Daily-Remaining"])
