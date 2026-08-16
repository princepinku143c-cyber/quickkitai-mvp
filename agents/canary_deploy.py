#!/usr/bin/env python3
"""
QuickKitAI - Canary Deploy (Enterprise Gap #3)
Route % of traffic to new agent version, monitor, promote/rollback.
No mocks - deterministic hash-based routing + state.
"""
import json, os, threading, hashlib

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "audit_logs", "canary.json")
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

def start(agent: str, canary_pct: int = 10):
    with _lock:
        s = _load()
        s[agent] = {"canary_pct": canary_pct, "stable": "v1", "canary": "v2", "promoted": False, "rolled_back": False}
        _save(s)
        return s[agent]

def route(agent: str, user_id: str) -> str:
    """Returns 'canary' or 'stable' based on hash of user_id vs canary_pct."""
    s = _load().get(agent)
    if not s or s.get("promoted"):
        return "stable"
    h = int(hashlib.md5(user_id.encode()).hexdigest(), 16) % 100
    return "canary" if h < s["canary_pct"] else "stable"

def promote(agent: str):
    with _lock:
        s = _load()
        if agent in s:
            s[agent]["promoted"] = True
            s[agent]["rolled_back"] = False
            _save(s)
        return s.get(agent)

def rollback(agent: str):
    with _lock:
        s = _load()
        if agent in s:
            s[agent]["rolled_back"] = True
            s[agent]["promoted"] = False
            _save(s)
        return s.get(agent)

def status(agent: str = None):
    s = _load()
    return s.get(agent) if agent else s

if __name__ == "__main__":
    start("youtube", 10)
    print("route u1:", route("youtube", "user_1"), "u2:", route("youtube", "user_2"))
    print("promote:", promote("youtube"))
