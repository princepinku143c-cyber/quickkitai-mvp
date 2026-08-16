#!/usr/bin/env python3
"""
QuickKitAI - Explainability (Enterprise Gap #11)
Records why an agent made a decision (factors + weights). Queryable.
No mocks - real log of decisions.
"""
import json, os, threading, time

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "audit_logs", "explain.json")
_lock = threading.Lock()

def _load():
    if os.path.exists(DATA):
        try:
            return json.load(open(DATA))
        except Exception:
            return []
    return []

def _save(s):
    os.makedirs(os.path.dirname(DATA), exist_ok=True)
    json.dump(s, open(DATA, "w"))

def record(agent: str, decision: str, factors: dict) -> dict:
    with _lock:
        s = _load()
        rec = {"ts": time.time(), "agent": agent, "decision": decision, "factors": factors}
        s.append(rec)
        s = s[-500:]
        _save(s)
        return rec

def explain(agent: str, last: int = 1) -> list:
    s = _load()
    mine = [r for r in s if r["agent"] == agent]
    return mine[-last:]

if __name__ == "__main__":
    record("youtube", "publish_blocked", {"policy": "double_approval", "provided": "single", "weight": 0.9})
    print(explain("youtube"))
