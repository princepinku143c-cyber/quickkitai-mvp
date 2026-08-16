#!/usr/bin/env python3
"""
QuickKitAI - Audit Log Engine (immutable, append-only)
Records every agent action: who/what/when/approval/result/rollback.
Compliance-grade (W3C PROV style provenance + why-trail).
"""
import os, json, time, threading
from datetime import datetime, timezone

AUDIT_DIR = "/opt/data/quickkitai_mvp/audit_logs"
os.makedirs(AUDIT_DIR, exist_ok=True)
_lock = threading.Lock()

def _now_iso():
    return datetime.now(timezone.utc).isoformat()

def log_action(
    agent: str,
    action: str,
    actor: str = "system",
    status: str = "success",
    detail: str = "",
    approval: str = "none",        # none | single | double | auto
    result: str = "",
    rollback: str = "",
    source: str = "",
) -> dict:
    """Append an immutable audit record."""
    rec = {
        "id": f"aud_{int(time.time()*1000)}_{os.urandom(2).hex()}",
        "ts": _now_iso(),
        "agent": agent,
        "action": action,
        "actor": actor,
        "status": status,
        "approval": approval,
        "detail": detail,
        "result": result,
        "rollback": rollback,
        "source": source,
    }
    with _lock:
        # Per-day file, append-only
        day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        path = os.path.join(AUDIT_DIR, f"audit_{day}.jsonl")
        with open(path, "a") as f:
            f.write(json.dumps(rec) + "\n")
    return rec

def get_logs(agent: str = None, limit: int = 100, since: str = None) -> list:
    """Read audit logs (newest first). Immutable - never edit existing."""
    logs = []
    files = sorted(os.listdir(AUDIT_DIR), reverse=True)
    for fn in files:
        if not fn.endswith(".jsonl"):
            continue
        with open(os.path.join(AUDIT_DIR, fn)) as f:
            for line in f:
                try:
                    r = json.loads(line.strip())
                except Exception:
                    continue
                if agent and r.get("agent") != agent:
                    continue
                logs.append(r)
                if len(logs) >= limit:
                    return logs
    return logs

def log_summary() -> dict:
    logs = get_logs(limit=10000)
    agents = {}
    for r in logs:
        a = r.get("agent", "unknown")
        agents[a] = agents.get(a, 0) + 1
    return {
        "total": len(logs),
        "by_agent": agents,
        "last_24h": sum(1 for r in logs if _is_recent(r.get("ts", ""), 86400)),
    }

def _is_recent(iso: str, secs: int) -> bool:
    try:
        then = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return (datetime.now(timezone.utc) - then).total_seconds() <= secs
    except Exception:
        return False

if __name__ == "__main__":
    log_action("youtube", "test_event", actor="prince", approval="single", result="ok")
    print(json.dumps(get_logs(limit=2), indent=2))
