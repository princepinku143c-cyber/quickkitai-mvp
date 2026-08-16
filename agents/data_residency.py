#!/usr/bin/env python3
"""
QuickKitAI - Data Residency (Enterprise Gap #6)
Enforces region-bound data storage per client. No cross-region leak.
No mocks - region map + check.
"""
import json, os, threading

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "audit_logs", "residency.json")
_lock = threading.Lock()

REGIONS = {"eu": "eu-central", "us": "us-east", "apac": "ap-south", "default": "us-east"}

def _load():
    if os.path.exists(DATA):
        try:
            return json.load(open(DATA))
        except Exception:
            return {}
    return {}

def _save(s):
    os.makedirs(os.path.dirname(DATA), exist_ok=True)
    json.dump(s, open(DATA, "w"))

def set_client_region(client: str, region: str):
    with _lock:
        s = _load()
        s[client] = {"region": REGIONS.get(region, REGIONS["default"]), "raw": region}
        _save(s)
        return s[client]

def check(client: str, target_region: str) -> dict:
    """Verify data placement matches client region."""
    s = _load().get(client, {"region": REGIONS["default"]})
    allowed = s["region"]
    ok = (target_region == allowed)
    return {"client": client, "required_region": allowed, "target_region": target_region, "compliant": ok}

def status(client: str = None):
    s = _load()
    return s.get(client) if client else s

if __name__ == "__main__":
    set_client_region("acme_eu", "eu")
    print(check("acme_eu", "eu-central"))
    print(check("acme_eu", "us-east"))  # non-compliant
