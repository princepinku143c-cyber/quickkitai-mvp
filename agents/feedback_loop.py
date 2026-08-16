#!/usr/bin/env python3
"""
QuickKitAI - Feedback Loop (Enterprise Gap #12)
Collects user ratings on agent outputs, aggregates, suggests tuning.
No mocks - real store + avg.
"""
import json, os, threading

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "audit_logs", "feedback.json")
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

def rate(agent: str, score: int, comment: str = "") -> dict:
    with _lock:
        s = _load()
        a = s.get(agent, {"scores": [], "comments": []})
        a["scores"].append(score)
        if comment:
            a["comments"].append(comment)
        s[agent] = a
        _save(s)
        avg = sum(a["scores"]) / len(a["scores"])
        return {"agent": agent, "avg": round(avg, 2), "count": len(a["scores"]),
                "trend": "up" if avg >= 3.5 else "needs_training"}

def status(agent: str = None):
    s = _load()
    if agent:
        a = s.get(agent, {"scores": []})
        avg = sum(a["scores"]) / len(a["scores"]) if a["scores"] else 0
        return {"agent": agent, "avg": round(avg, 2), "count": len(a["scores"])}
    return {k: {"avg": round(sum(v["scores"]) / len(v["scores"]), 2) if v["scores"] else 0,
                 "count": len(v["scores"])} for k, v in s.items()}

if __name__ == "__main__":
    rate("youtube", 5)
    rate("youtube", 4)
    print(status("youtube"))
