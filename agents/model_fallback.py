#!/usr/bin/env python3
"""
QuickKitAI - Model Fallback (Enterprise Gap #2)
If primary provider/model fails, auto-route to backup. Tracks health + last used.
No mocks - real selection logic + state persistence.
"""
import json, os, threading

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "audit_logs", "model_fallback.json")
_lock = threading.Lock()

DEFAULT = {
    "agents": {},  # agent -> {primary, backup, last_used, fails, healthy}
}

def _load():
    if os.path.exists(DATA):
        try:
            return json.load(open(DATA))
        except Exception:
            return json.loads(json.dumps(DEFAULT))
    return json.loads(json.dumps(DEFAULT))

def _save(s):
    os.makedirs(os.path.dirname(DATA), exist_ok=True)
    json.dump(s, open(DATA, "w"))

def configure(agent: str, primary: str, backup: str):
    with _lock:
        s = _load()
        s["agents"][agent] = {"primary": primary, "backup": backup, "last_used": primary, "fails": 0, "healthy": True}
        _save(s)
        return s["agents"][agent]

def select(agent: str) -> dict:
    """Returns active model for agent. If primary marked unhealthy, use backup."""
    with _lock:
        s = _load()
        a = s["agents"].get(agent)
        if not a:
            return {"agent": agent, "model": None, "source": "unconfigured", "healthy": True}
        active = a["primary"] if a["healthy"] else a["backup"]
        return {"agent": agent, "model": active, "source": "primary" if a["healthy"] else "backup", "healthy": a["healthy"]}

def report_failure(agent: str):
    """Call when primary call fails -> mark unhealthy, switch to backup."""
    with _lock:
        s = _load()
        a = s["agents"].get(agent)
        if not a:
            return None
        a["fails"] += 1
        a["healthy"] = False
        a["last_used"] = a["backup"]
        _save(s)
        return {"agent": agent, "switched_to": a["backup"], "fails": a["fails"]}

def report_success(agent: str):
    """Call on success -> reset health (primary recovers)."""
    with _lock:
        s = _load()
        a = s["agents"].get(agent)
        if not a:
            return None
        a["healthy"] = True
        a["last_used"] = a["primary"]
        a["fails"] = 0
        _save(s)
        return a

def status(agent: str = None):
    s = _load()
    if agent:
        return s["agents"].get(agent, {})
    return s["agents"]

if __name__ == "__main__":
    configure("youtube", "runway-gen4", "pollinations_free")
    print("before:", select("youtube"))
    print("fail:", report_failure("youtube"))
    print("after fail:", select("youtube"))
    print("recover:", report_success("youtube"))
    print("after recover:", select("youtube"))
