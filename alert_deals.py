"""Lesson 7.4: email me the deals from filter_deals.py, each deal only once.

Run it from the repo folder: python alert_deals.py
Or let cron run it every 15 minutes (see the README).
alerted.db keeps only a SHA-256 hash of each emailed eBay item id.
No eBay item id, title or link is saved. They go only into the email.
"""
import hashlib
import os
import smtplib
import sqlite3
from email.message import EmailMessage
from pathlib import Path

from dotenv import load_dotenv

from filter_deals import find_deals                 # 7.3: the deals that pass

db = sqlite3.connect(Path(__file__).resolve().parent / "alerted.db")
db.execute("CREATE TABLE IF NOT EXISTS alerted (hash TEXT PRIMARY KEY)")


def fingerprint(item):
    """A one-way hash of the item id. Never the id itself."""
    return hashlib.sha256(item["itemId"].encode()).hexdigest()


def is_new(item):
    row = db.execute("SELECT 1 FROM alerted WHERE hash = ?",
                     (fingerprint(item),)).fetchone()
    return row is None


def send_email(rows):
    """One email for all new deals: score, price and eBay link."""
    msg = EmailMessage()
    msg["Subject"] = f"{len(rows)} new deal(s): Umbreon ex 161/131"
    msg["From"] = os.environ["SMTP_USER"]
    msg["To"] = os.environ["ALERT_TO"]
    msg.set_content("\n".join(f"{score:6.1f}  {ask:8.2f}  {item['itemWebUrl']}"
                              for score, ask, item in rows))
    with smtplib.SMTP(os.environ["SMTP_HOST"], int(os.environ["SMTP_PORT"]),
                      timeout=30) as smtp:
        smtp.starttls()                             # encrypt before the password
        smtp.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        smtp.send_message(msg)


if __name__ == "__main__":
    load_dotenv()                                   # reads your .env
    fair, scored, kept = find_deals()
    new = [row for row in kept if is_new(row[2])]
    if new:
        send_email(new)                             # no email, no hash saved
        db.executemany("INSERT INTO alerted VALUES (?)",
                       [(fingerprint(row[2]),) for row in new])
        db.commit()
    print(f"{len(kept)} deals, {len(new)} new, {1 if new else 0} email sent")
