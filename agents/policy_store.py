#!/usr/bin/env python3
"""
QuickKitAI - Central Policy Store (P3.1 - doc 23,25)
Single runtime policy enforced across all agents. Stored as JSON, editable via API.
Policy cards: approval required, cost cap, scope enforcement, content scan, kill-on-leak.
"""
import os, json, threading
from datetime import datetime, timezone

BASE = "/opt/data/quickkitai_mvp"
POLICY_FILE = os.path.join(BASE, "audit_logs", "policy_store.json")
os.makedirs(os.path.dirname(POLICY_FILE), exist_ok=True)
_lock = threading.Lock()

DEFAULT_POLICY = {
    "version": "1.0",
    "updated": "",
    "rules": {
        "approval_required": True,          # doc 6
        "double_approval_agents": ["youtube"],
        "cost_cap_enforced": True,           # doc 10
        "cost_warn_pct": 80,
        "cost_halt_pct": 90,
        "scope_enforced": True,              # doc 3,5
        "content_scan_enforced": True,        # doc 15
        "kill_on_leak": True,                 # doc 17,19
        "min_data_only": True,                # doc 7
        "audit_immutable": True,              # doc 22
        "no_secrets_frontend": True,          # doc 24
        "human_review_before_publish": True,  # doc 11,12
    },
    "notes": "All agents must read this policy before executing any action.",
}

def _now(): return datetime.now(timezone.utc).isoformat()

def load_policy() -> dict:
    if os.path.exists(POLICY_FILE):
        try:
            return json.load(open(POLICY_FILE))
        except Exception:
            pass
    p = dict(DEFAULT_POLICY)
    p["updated"] = _now()
    save_policy(p)
    return p

def save_policy(policy: dict) -> dict:
    policy["updated"] = _now()
    with _lock:
        with open(POLICY_FILE, "w") as f:
            json.dump(policy, f, indent=2)
    return policy

def get_rule(key: str):
    return load_policy()["rules"].get(key)

def check_action(agent: str, action: str, provided_approval: str = "none") -> dict:
    """Central gate: checks policy before any action. Returns allow/deny + reason."""
    p = load_policy()["rules"]
    # approval
    if action in ("publish", "delete", "send", "connect", "deploy") and p.get("approval_required"):
        needed = "double" if agent in p.get("double_approval_agents", []) else "single"
        if needed == "double" and provided_approval != "double":
            return {"allow": False, "reason": f"policy: approval double required for {action}", "policy_key": "approval_required"}
        if needed == "single" and provided_approval not in ("single", "double"):
            return {"allow": False, "reason": f"policy: approval single required for {action}", "policy_key": "approval_required"}
        return {"allow": True, "reason": "policy ok", "policy_key": "approval_required"}
    # cost
    if action == "cost_breach" and p.get("cost_cap_enforced"):
        return {"allow": False, "reason": "policy: cost cap enforced", "policy_key": "cost_cap_enforced"}
    return {"allow": True, "reason": "policy ok", "policy_key": "none"}

if __name__ == "__main__":
    print("load:", json.dumps(load_policy()["rules"], indent=1)[:300])
    print("check publish youtube:", check_action("youtube", "publish"))
    print("check draft:", check_action("youtube", "draft"))
