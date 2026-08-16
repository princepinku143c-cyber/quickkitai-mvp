#!/usr/bin/env python3
"""
QuickKitAI - Multi-tenant Billing (Enterprise Gap #13)
Tracks per-client spend from cost_tracker. Isolated ledgers.
No mocks - real per-client aggregation.
"""
import json, os, threading

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "audit_logs", "billing.json")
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

def charge(client: str, agent: str, amount: float) -> dict:
    with _lock:
        s = _load()
        c = s.get(client, {"total": 0.0, "agents": {}})
        c["total"] += amount
        c["agents"][agent] = c["agents"].get(agent, 0.0) + amount
        s[client] = c
        _save(s)
        return {"client": client, "total": round(c["total"], 2), "agent": agent, "amount": amount}

def invoice(client: str) -> dict:
    s = _load().get(client, {"total": 0.0, "agents": {}})
    return {"client": client, "total": round(s["total"], 2), "by_agent": s["agents"]}

def all_clients() -> dict:
    return {k: {"total": round(v["total"], 2)} for k, v in _load().items()}

if __name__ == "__main__":
    charge("acme", "youtube", 2.5)
    charge("acme", "seo", 1.0)
    print(invoice("acme"))
