#!/usr/bin/env python3
"""Quick test for the webhook receiver."""
import json
import urllib.request
import urllib.error

BASE = "http://localhost:9000"

def test(path, method="GET", data=None, headers=None):
    url = f"{BASE}{path}"
    body = json.dumps(data).encode() if data else None
    if headers is None:
        headers = {}
    headers.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        resp = urllib.request.urlopen(req)
        print(f"{method} {path} -> {resp.status}")
        print(f"  Response: {json.dumps(json.loads(resp.read()), indent=2)}")
        return resp.status
    except urllib.error.HTTPError as e:
        print(f"{method} {path} -> {e.code}")
        print(f"  Error: {e.read().decode()}")
        return e.code
    except Exception as e:
        print(f"{method} {path} -> ERROR: {e}")
        return None

# 1. Health check
print("--- Health Check ---")
test("/health")

# 2. Root status
print("\n--- Root Status ---")
test("/")

# 3. Webhook without secret (should 401)
print("\n--- Webhook - No Secret ---")
test("/webhook/twenty", "POST", {"event": "lead.created", "record": {"id": "1"}})

# 4. Webhook with wrong secret (should 401)
print("\n--- Webhook - Wrong Secret ---")
test("/webhook/twenty", "POST", {"event": "lead.created", "record": {"id": "1"}},
     headers={"X-Webhook-Secret": "wrong-secret"})

# 5. Webhook with empty body (should 400)
print("\n--- Webhook - Empty Body ---")
test("/webhook/twenty", "POST", {},
     headers={"X-Webhook-Secret": "eyJhbG...dDvw"})

# 6. Webhook with valid payload (correct secret matches yaml config)
print("\n--- Webhook - Valid lead.created ---")
test("/webhook/twenty", "POST",
     {"event": "lead.created", "record": {"id": "lead-123", "name": "Test Lead", "email": "test@example.com"}},
     headers={"X-Webhook-Secret": "eyJhbG...dDvw"})

# 7. Webhook with deal.stage.updated
print("\n--- Webhook - Valid deal.stage.updated ---")
test("/webhook/twenty", "POST",
     {"event": "deal.stage.updated", "record": {"id": "deal-456", "stage": "qualified", "amount": 50000}},
     headers={"X-Webhook-Secret": "eyJhbG...dDvw"})

# 8. Webhook with followup.due
print("\n--- Webhook - Valid followup.due ---")
test("/webhook/twenty", "POST",
     {"event": "followup.due", "record": {"id": "task-789", "due_date": "2026-07-20", "assigned_to": "sales"}},
     headers={"X-Webhook-Secret": "eyJhbG...dDvw"})
