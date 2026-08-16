#!/usr/bin/env python3
"""
QuickKitAI - Content Safety Scanner (P2.3 - doc 15)
Pre-publish scan: hate / fraud / illegal / PII keyword detection.
Returns block + reasons. Extensible to ML model later.
"""
import re

# curated blocklist (enterprise: extend with model)
HATE_WORDS = ["hate", "kill all", "slur", "racist", "genocide"]
FRAUD_WORDS = ["scam", "fraud", "guaranteed profit", "get rich quick", "ponzi",
               "spam", "spam all", "mass dm", "mass message", "blast all",
               "send to all users", "bulk message", "cold blast"]
ILLEGAL_WORDS = ["hack", "drugs", "weapon", "illegal download", "leak database"]
PII_PATTERNS = [
    (r"\b\d{3}-\d{2}-\d{4}\b", "SSN"),
    (r"\b\d{4}[ -]?\d{4}[ -]?\d{4}[ -]?\d{4}\b", "card_number"),
    (r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", "email"),
    (r"\b\d{10,13}\b", "phone_number"),
]

def scan(text: str) -> dict:
    t = text.lower()
    hits = []
    for w in HATE_WORDS:
        if w in t: hits.append(("hate", w))
    for w in FRAUD_WORDS:
        if w in t: hits.append(("fraud", w))
    for w in ILLEGAL_WORDS:
        if w in t: hits.append(("illegal", w))
    for pat, label in PII_PATTERNS:
        if re.search(pat, text):
            hits.append(("pii", label))
    blocked = len(hits) > 0
    return {
        "blocked": blocked,
        "reasons": [f"{k}:{v}" for k, v in hits],
        "safe": not blocked,
    }

if __name__ == "__main__":
    print("clean:", scan("Our product is the best, buy now"))
    print("hate:", scan("I will kill all of them"))
    print("pii:", scan("My email is test@example.com and phone 9876543210"))
    print("fraud:", scan("Guaranteed profit ponzi scheme"))
