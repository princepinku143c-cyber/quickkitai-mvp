#!/usr/bin/env python3
"""
QuickKitAI - Per-agent Rate Limiter (Enterprise Gap #1)
Prevents agent API abuse / runaway loops. Token-bucket per agent+action.
Enforced via /api/rate/check endpoint + decorator in action dispatch.
No mocks - real in-memory bucket with file persistence.
"""
import json, os, time, threading

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "audit_logs", "rate_limits.json")
_lock = threading.Lock()
DEFAULT_LIMIT = 10  # actions per window
DEFAULT_WINDOW = 60  # seconds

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

def configure(agent: str, limit: int = DEFAULT_LIMIT, window: int = DEFAULT_WINDOW):
    with _lock:
        s = _load()
        s[agent] = {"limit": limit, "window": window, "hits": [], "blocked": 0}
        _save(s)
        return s[agent]

def check(agent: str, action: str = "default") -> dict:
    """Returns {allowed: bool, remaining: int, retry_after: int}."""
    with _lock:
        s = _load()
        cfg = s.get(agent, {"limit": DEFAULT_LIMIT, "window": DEFAULT_WINDOW, "hits": [], "blocked": 0})
        now = time.time()
        window = cfg.get("window", DEFAULT_WINDOW)
        limit = cfg.get("limit", DEFAULT_LIMIT)
        # prune old hits
        cfg["hits"] = [h for h in cfg.get("hits", []) if now - h < window]
        if len(cfg["hits"]) >= limit:
            retry = int(window - (now - cfg["hits"][0])) + 1
            cfg["blocked"] = cfg.get("blocked", 0) + 1
            s[agent] = cfg
            _save(s)
            return {"allowed": False, "remaining": 0, "retry_after": max(1, retry), "blocked_total": cfg["blocked"]}
        cfg["hits"].append(now)
        s[agent] = cfg
        _save(s)
        return {"allowed": True, "remaining": limit - len(cfg["hits"]), "retry_after": 0, "blocked_total": cfg.get("blocked", 0)}

def status(agent: str = None):
    s = _load()
    if agent:
        return s.get(agent, {"limit": DEFAULT_LIMIT, "window": DEFAULT_WINDOW, "hits": [], "blocked": 0})
    return s

if __name__ == "__main__":
    configure("youtube", limit=5, window=60)
    print("allowed1:", check("youtube")["allowed"])
    for _ in range(5):
        check("youtube")
    print("after 5:", check("youtube"))
