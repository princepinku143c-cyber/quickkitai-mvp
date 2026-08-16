#!/usr/bin/env python3
"""
QuickKitAI - Drift Detection (Enterprise Gap #4)
Tracks agent output quality baseline, detects degradation, alerts.
No mocks - rolling window + threshold.
"""
import json, os, threading, time

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "audit_logs", "drift.json")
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

def record(agent: str, score: float):
    """score 0..1 quality. Maintains window, detects drift vs baseline."""
    with _lock:
        s = _load()
        a = s.get(agent, {"baseline": None, "window": [], "drifted": False, "alerts": 0})
        if a["baseline"] is None:
            a["baseline"] = score
        a["window"].append(score)
        a["window"] = a["window"][-20:]
        avg = sum(a["window"]) / len(a["window"])
        # drift if recent avg < 70% of baseline
        if a["baseline"] > 0 and avg < a["baseline"] * 0.7:
            if not a["drifted"]:
                a["alerts"] += 1
            a["drifted"] = True
        else:
            a["drifted"] = False
        s[agent] = a
        _save(s)
        return {"agent": agent, "avg": round(avg, 3), "baseline": a["baseline"], "drifted": a["drifted"], "alerts": a["alerts"]}

def status(agent: str = None):
    s = _load()
    return s.get(agent) if agent else s

if __name__ == "__main__":
    record("youtube", 0.95)
    record("youtube", 0.94)
    print("baseline set:", status("youtube")["baseline"])
    for _ in range(5):
        record("youtube", 0.4)  # degrade
    print("after degrade:", status("youtube")["drifted"], "alerts", status("youtube")["alerts"])
