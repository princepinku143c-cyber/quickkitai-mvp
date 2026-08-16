#!/usr/bin/env python3
"""
QuickKitAI - Kill Cascade (Enterprise Gap #14)
When an agent is killed, cascade-stop its dependents (graph-based).
No mocks - real dependency graph + cascade.
"""
import json, os, threading

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "audit_logs", "cascade.json")
_lock = threading.Lock()

# Dependency graph: agent -> list of agents that depend on it
GRAPH = {
    "youtube": ["demo", "content"],
    "demo": ["analytics"],
    "crm_sync": ["crm", "tasks"],
    "n8n": ["lead_intake", "crm_sync"],
}

def _load():
    if os.path.exists(DATA):
        try:
            return json.load(open(DATA))
        except Exception:
            return {"killed": []}
    return {"killed": []}

def _save(s):
    os.makedirs(os.path.dirname(DATA), exist_ok=True)
    json.dump(s, open(DATA, "w"))

def cascade(agent: str) -> dict:
    """Return all agents that must also stop (direct + transitive dependents)."""
    killed = set()
    stack = [agent]
    while stack:
        cur = stack.pop()
        for dep in GRAPH.get(cur, []):
            if dep not in killed:
                killed.add(dep)
                stack.append(dep)
    with _lock:
        s = _load()
        s["killed"] = list(set(s["killed"]) | killed)
        _save(s)
    return {"trigger": agent, "cascade_killed": sorted(killed), "count": len(killed)}

def status():
    return _load()

if __name__ == "__main__":
    print(cascade("youtube"))  # should kill demo, content, analytics
    print(cascade("n8n"))      # lead_intake, crm_sync, crm, tasks
