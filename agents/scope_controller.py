#!/usr/bin/env python3
"""
QuickKitAI - Scope Controller (P2.2 - doc 3,5)
Per-agent allowed/forbidden task list. Enforced at action dispatch.
"""
import os, json, threading
from datetime import datetime, timezone

BASE = "/opt/data/quickkitai_mvp"
SCOPE_FILE = os.path.join(BASE, "audit_logs", "scope_state.json")
os.makedirs(os.path.dirname(SCOPE_FILE), exist_ok=True)
_lock = threading.Lock()

DEFAULT_FORBIDDEN = ["spam", "mass_dm", "hate", "fraud", "impersonate", "delete_client", "illegal"]

def _now(): return datetime.now(timezone.utc).isoformat()

def _load() -> dict:
    if os.path.exists(SCOPE_FILE):
        try:
            return json.load(open(SCOPE_FILE))
        except Exception:
            pass
    return {"agents": {}}

def _save(s: dict):
    s["updated"] = _now()
    with open(SCOPE_FILE, "w") as f:
        json.dump(s, f, indent=2)

def set_scope(agent: str, allowed: list = None, forbidden: list = None) -> dict:
    with _lock:
        s = _load()
        a = s["agents"].setdefault(agent, {"allowed": [], "forbidden": list(DEFAULT_FORBIDDEN)})
        if allowed is not None:
            a["allowed"] = allowed
        if forbidden is not None:
            a["forbidden"] = forbidden
        _save(s)
    return s["agents"][agent]

def check_scope(agent: str, task: str) -> dict:
    """Return whether task is allowed. Blocks if matches forbidden."""
    s = _load()
    a = s["agents"].get(agent, {"allowed": [], "forbidden": list(DEFAULT_FORBIDDEN)})
    task_l = task.lower()
    for f in a["forbidden"]:
        if f.lower() in task_l:
            return {"agent": agent, "task": task, "allowed": False, "reason": f"matches forbidden: {f}"}
    if a["allowed"]:
        for al in a["allowed"]:
            if al.lower() in task_l:
                return {"agent": agent, "task": task, "allowed": True, "reason": f"matches allowed: {al}"}
        return {"agent": agent, "task": task, "allowed": False, "reason": "not in allowed list"}
    # No allowed list defined -> allow only if nothing forbidden matches (open mode)
    return {"agent": agent, "task": task, "allowed": True, "reason": "no scope restriction (open)"}

if __name__ == "__main__":
    set_scope("youtube", allowed=["post_video", "research"], forbidden=["spam", "mass_dm"])
    print("research:", check_scope("youtube", "research competitors"))
    print("spam:", check_scope("youtube", "spam 500 users"))
    print("random:", check_scope("youtube", "delete everything"))
