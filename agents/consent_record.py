#!/usr/bin/env python3
"""
QuickKitAI - Consent Record (Enterprise Gap #7)
Records user consent for data processing / agent actions. Backend store.
No mocks - real persistence.
"""
import json, os, threading, time

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "audit_logs", "consent.json")
_lock = threading.Lock()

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

def grant(user: str, scope: str, version: str = "1.0") -> dict:
    with _lock:
        s = _load()
        rec = {"user": user, "scope": scope, "version": version, "granted_at": time.time(), "revoked": False}
        s[f"{user}:{scope}"] = rec
        _save(s)
        return rec

def revoke(user: str, scope: str):
    with _lock:
        s = _load()
        key = f"{user}:{scope}"
        if key in s:
            s[key]["revoked"] = True
            _save(s)
        return s.get(key)

def has_consent(user: str, scope: str) -> bool:
    s = _load()
    rec = s.get(f"{user}:{scope}")
    return bool(rec and not rec.get("revoked"))

def status(user: str = None):
    s = _load()
    if user:
        return {k: v for k, v in s.items() if k.startswith(user + ":")}
    return s

if __name__ == "__main__":
    grant("prince", "data_processing")
    print("consent:", has_consent("prince", "data_processing"))
    revoke("prince", "data_processing")
    print("after revoke:", has_consent("prince", "data_processing"))
