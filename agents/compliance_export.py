#!/usr/bin/env python3
"""
QuickKitAI - Compliance Export (Enterprise Gap #8)
Generates SOC2/ISO-style compliance snapshot from audit + policy state.
No mocks - real data aggregation.
"""
import json, os, time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "audit_logs")

def export(client: str = "all") -> dict:
    """Aggregate compliance evidence: policy, audit count, controls."""
    out = {"generated_at": datetime.now(timezone.utc).isoformat(),
           "client": client, "framework": "SOC2-TypeII+ISO27001",
           "controls": {}}
    # Policy
    try:
        from agents.policy_store import load_policy
        pol = load_policy()["rules"]
        out["controls"]["approval_gate"] = pol.get("approval_required")
        out["controls"]["content_scan"] = pol.get("content_scan_enforced")
        out["controls"]["audit_immutable"] = pol.get("audit_immutable")
    except Exception as e:
        out["controls"]["policy_error"] = str(e)[:80]
    # Audit volume
    try:
        from agents.audit_engine import get_logs
        logs = get_logs()
        out["audit_total"] = len(logs)
        out["audit_blocked"] = sum(1 for l in logs if l.get("status") == "blocked")
    except Exception as e:
        out["audit_error"] = str(e)[:80]
    # Rate limiter
    try:
        from agents.rate_limiter import status as rl_status
        out["rate_limited_agents"] = len(rl_status())
    except Exception:
        pass
    out["status"] = "COMPLIANT" if out["controls"].get("audit_immutable") else "REVIEW"
    return out

if __name__ == "__main__":
    print(json.dumps(export(), indent=2)[:400])
