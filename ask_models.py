"""Lesson 7.6: ask several vision models, then combine their answers.

Run it from the repo folder: python ask_models.py
It runs the 7.3 filters, sends the same photos and prompt from 7.5
to each model in CONDITION_MODELS, and combines the answers:
the condition most models agree on, their median confidence,
and every flaw any model saw. A tie, or fewer than 2 good answers,
gives "unsure". Still a guess, not a grade.
The photo links go only into the requests. Nothing from eBay is saved.
"""
import os
import sys
import statistics
from collections import Counter

import requests
from dotenv import load_dotenv

from check_condition import PROMPT, URL, parse_verdict, photo_urls, unsure
from filter_deals import find_deals                 # 7.3: the deals that pass

MIN_VOTES = 2                                       # fewer good answers: unsure


def post(model, urls, key):
    """The 7.5 request: same prompt and photos, to one model."""
    content = [{"type": "text", "text": PROMPT}]
    content += [{"type": "image_url", "image_url": {"url": url}}
                for url in urls]
    return requests.post(
        URL,
        headers={"Authorization": f"Bearer {key}"},
        json={"model": model,
              "messages": [{"role": "user", "content": content}],
              "provider": {"data_collection": "deny"}},
        timeout=60,
    )


def ask(model, urls):
    """The 7.5 request, sent to one named model."""
    key = os.environ["OPENROUTER_API_KEY"]          # no key: stop the run
    try:
        r = post(model, urls, key)
        r.raise_for_status()
        return parse_verdict(r.json()["choices"][0]["message"]["content"])
    except requests.HTTPError:
        if r.status_code in (401, 403):
            raise                                   # bad key: stop the run
        print(f"{model}: HTTP {r.status_code}", file=sys.stderr)
        return unsure()                             # this model failed
    except (requests.RequestException, LookupError, TypeError, ValueError):
        return unsure()                             # this model failed


def combine(verdicts):
    """Majority vote, median confidence, every flaw. Tie: unsure."""
    good = [v for v in verdicts if v["condition"] != "unsure"]
    votes = Counter(v["condition"] for v in good).most_common()
    if len(good) < MIN_VOTES:
        return unsure()                             # too few answers
    if len(votes) > 1 and votes[0][1] == votes[1][1]:
        return unsure()                             # a tie
    winner = votes[0][0]
    agree = [v["confidence"] for v in good if v["condition"] == winner]
    flaws = [flaw for v in good for flaw in v["flaws"]]
    return {"condition": winner,
            "confidence": statistics.median(agree),
            "flaws": list(dict.fromkeys(flaws))}     # each flaw once


def ask_models(urls, models):
    """Every model's answer, then the combined one."""
    if not urls:
        return [unsure() for _ in models], unsure()  # no photo, no guess
    verdicts = [ask(model, urls) for model in models]
    return verdicts, combine(verdicts)


if __name__ == "__main__":
    load_dotenv()                                   # reads your .env
    models = [m.strip() for m in os.environ["CONDITION_MODELS"].split(",")
              if m.strip()]                         # skip empty names
    fair, scored, kept = find_deals()
    for score, ask_price, item in kept:
        verdicts, verdict = ask_models(photo_urls(item), models)
        print(f"{score:6.1f}  {ask_price:8.2f}  {verdict['condition']}"
              f" ({verdict['confidence']:.0%})  {item['itemWebUrl']}")
        print("        votes: " + ", ".join(v["condition"] for v in verdicts))
        for flaw in verdict["flaws"]:
            print(f"        - {flaw}")
