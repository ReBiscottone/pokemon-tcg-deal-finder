"""Lesson 7.5: a second opinion on condition, from the listing photos.

Run it from the repo folder: python check_condition.py
It runs the 7.3 filters, then asks one vision model on OpenRouter
to look at the eBay photos of each deal. The answer is a guess,
not a grade: it helps you pick which deals to look at closer.
The photo links go only into the request. Nothing from eBay is saved.
"""
import json
import os

import requests
from dotenv import load_dotenv

from filter_deals import find_deals                 # 7.3: the deals that pass

URL = "https://openrouter.ai/api/v1/chat/completions"
MAX_PHOTOS = 6
CONDITIONS = ["Near Mint", "Lightly Played", "Moderately Played",
              "Heavily Played", "Damaged"]      # TCGplayer's scale

PROMPT = """These photos show one ungraded Pokemon card for sale.
Judge its condition on TCGplayer's scale: Near Mint, Lightly Played,
Moderately Played, Heavily Played or Damaged.
List only the flaws you can see: whitening, scratches, dents, bends.
Answer with JSON only, like this:
{"condition": "Near Mint", "confidence": 0.7, "flaws": ["..."]}
confidence is from 0 to 1. Photos too few or too blurry: "unsure"."""


def photo_urls(item):
    """Main photo first, then the rest. Links only, never saved."""
    urls = [item.get("image", {}).get("imageUrl")]
    for photo in item.get("additionalImages", []):
        urls.append(photo.get("imageUrl"))
    return [url for url in urls if url][:MAX_PHOTOS]


def ask_model(urls):
    """One request: the prompt, then one image part per photo."""
    content = [{"type": "text", "text": PROMPT}]
    content += [{"type": "image_url", "image_url": {"url": url}}
                for url in urls]
    r = requests.post(
        URL,
        headers={"Authorization":
                 f"Bearer {os.environ['OPENROUTER_API_KEY']}"},
        json={"model": os.environ["CONDITION_MODEL"],   # from .env
              "messages": [{"role": "user", "content": content}],
              "provider": {"data_collection": "deny"}},
        timeout=60,
    )
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


def unsure():
    """The safe answer when we can't trust the model's answer."""
    return {"condition": "unsure", "confidence": 0.0, "flaws": []}


def parse_verdict(text):
    """Keep the answer only if it has the shape we asked for."""
    try:
        data = json.loads(text[text.index("{"):text.rindex("}") + 1])
        condition = data["condition"]
        confidence = float(data["confidence"])
        flaws = data.get("flaws", [])
    except (ValueError, KeyError, TypeError, AttributeError):
        return unsure()                             # bad JSON
    if (condition not in CONDITIONS or not 0 <= confidence <= 1
            or not isinstance(flaws, list)):
        return unsure()                             # off the scale
    return {"condition": condition, "confidence": confidence,
            "flaws": [str(flaw) for flaw in flaws]}


def check_condition(urls):
    """A second opinion on condition from the photos. Not a grade."""
    if not urls:
        return unsure()                         # no photo, no guess
    return parse_verdict(ask_model(urls))


if __name__ == "__main__":
    load_dotenv()                                   # reads your .env
    fair, scored, kept = find_deals()
    for score, ask, item in kept:
        verdict = check_condition(photo_urls(item))
        print(f"{score:6.1f}  {ask:8.2f}  {verdict['condition']}"
              f" ({verdict['confidence']:.0%})  {item['itemWebUrl']}")
        for flaw in verdict["flaws"]:
            print(f"        - {flaw}")
