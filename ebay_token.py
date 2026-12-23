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
print(r.json()["expires_in"])
