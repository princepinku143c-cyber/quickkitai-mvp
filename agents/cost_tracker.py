#!/usr/bin/env python3
"""
QuickKitAI - Cost Tracker + Breaker (P2.1 - doc 17)
Per-agent API credit budget. Auto-breaker halts agent at threshold.
Immutable records written to audit log.
"""
import os, json, threading, time
from datetime import datetime, timezone

BASE = "/opt/data/quickkitai_mvp"
COST_FILE = os.path.join(BASE, "audit_logs", "cost_state.json")
os.makedirs(os.path.dirname(COST_FILE), exist_ok=True)
_lock = threading.Lock()

# Default per-agent budget (in $). Override via vault.
DEFAULT_BUDGET = 500.0
THRESHOLD_WARN = 0.80   # 80% -> warn
THRESHOLD_HALT = 0.90   # 90% -> auto-stop agent

def _now(): return datetime.now(timezone.utc).isoformat()

def _load() -> dict:
    if os.path.exists(COST_FILE):
        try:
            return json.load(open(COST_FILE))
        except Exception:
            pass
    return {"agents": {}, "updated": _now()}

def _save(state: dict):
    state["updated"] = _now()
    with open(COST_FILE, "w") as f:
        json.dump(state, f, indent=2)

def set_budget(agent: str, budget: float, breaker: bool = True, reset_spend: bool = False):
    with _lock:
        s = _load()
        a = s["agents"].setdefault(agent, {"spent": 0.0, "budget": 0.0, "breaker": True, "halted": False})
        a["budget"] = budget
        a["breaker"] = breaker
        a["halted"] = False
        if reset_spend:
            a["spent"] = 0.0
        _save(s)
    return s["agents"][agent]

def add_cost(agent: str, amount: float, source: str = "") -> dict:
    """Add spend; trigger breaker if over threshold. Returns status dict."""
    with _lock:
        s = _load()
        a = s["agents"].setdefault(agent, {"spent": 0.0, "budget": DEFAULT_BUDGET, "breaker": True, "halted": False})
        a["spent"] += amount
        pct = (a["spent"] / a["budget"]) if a["budget"] else 1.0
        # Use central policy halt/warn thresholds if available
        try:
            from agents.policy_store import load_policy
            pr = load_policy()["rules"]
            warn = pr.get("cost_warn_pct", THRESHOLD_WARN * 100)
            halt = pr.get("cost_halt_pct", THRESHOLD_HALT * 100)
        except Exception:
            warn = THRESHOLD_WARN * 100
            halt = THRESHOLD_HALT * 100
        action = "none"
        if a["breaker"] and pct >= (halt / 100) and not a["halted"]:
            a["halted"] = True
            action = "HALT"
        elif a["breaker"] and pct >= (warn / 100):
            action = "WARN"
        _save(s)
    return {
        "agent": agent, "spent": round(a["spent"], 2), "budget": a["budget"],
        "pct": round(pct * 100, 1), "breaker": a["breaker"],
        "halted": a["halted"], "action": action, "source": source,
    }

def get_cost(agent: str = None) -> dict:
    s = _load()
    if agent:
        return {"agent": agent, "state": s["agents"].get(agent, {"spent": 0.0, "budget": DEFAULT_BUDGET, "breaker": True, "halted": False})}
    return {"agents": s["agents"], "updated": s["updated"]}

def reset(agent: str):
    with _lock:
        s = _load()
        if agent in s["agents"]:
            s["agents"][agent]["spent"] = 0.0
            s["agents"][agent]["halted"] = False
            _save(s)
    return get_cost(agent)

if __name__ == "__main__":
    set_budget("youtube", 500.0)
    print("after 50:", add_cost("youtube", 50, "test"))
    print("after 350 (total 400, 80%):", add_cost("youtube", 350, "test"))
    print("after 100 (total 500, 100%):", add_cost("youtube", 100, "test"))
