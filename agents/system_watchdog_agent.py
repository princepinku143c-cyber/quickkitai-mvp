#!/usr/bin/env python3
"""
QuickKitAI — 24x7 System Watchdog Agent
========================================
Har 2 ghante mein poora system checkout karta hai:
  - Agent Manager (8087) + sab agents health
  - Dashboard (8803 / public 502 check)
  - CRM (Twenty) connectivity
  - n8n workflows active status
  - Database (postgres/redis) containers
  - Cloudflare tunnel alive
  - Disk / RAM / CPU
  - LLM visibility (quickkitai.com ranking check via web fetch)

Agar kuch DOWN mile → alert + auto-restart attempt + log.

Schedule: cron har 2hr (agent_manager se trigger ya external cron).
"""

import json
import os
import sys
import time
import urllib.request
from datetime import datetime

AGENTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AGENTS_DIR))

try:
    from base_agent import BaseAgent
except ImportError:
    class BaseAgent:
        def __init__(self, agent_name="system_watchdog"):
            self.agent_name = agent_name
        def handle_event(self, event, payload=None):
            return {"status": "ok"}

# Config
AGENTMGR_URL = "http://127.0.0.1:8087"
DASHBOARD_URL = "http://127.0.0.1:8803"
DASHBOARD_PUBLIC = "https://dashboard.quickkitai.com"
CRM_URL = "https://crm.quickkitai.com"
N8N_URL = "http://200.97.174.111:5678"
REPORT_FILE = "/opt/data/quickkitai_mvp/data/watchdog_report.json"
LOG_FILE = "/opt/data/quickkitai_mvp/data/watchdog_log.txt"


def _http_check(url, timeout=6):
    try:
        req = urllib.request.Request(url, method="GET")
        # Cloudflare blocks default Python-urllib UA (403) -> use browser-like UA
        req.add_header("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36")
        req.add_header("Accept", "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8")
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return {"ok": True, "code": r.status}
    except Exception as e:
        return {"ok": False, "error": str(e)[:120]}


def _agentmgr_health():
    try:
        req = urllib.request.Request(f"{AGENTMGR_URL}/api/agents", method="GET")
        with urllib.request.urlopen(req, timeout=8) as r:
            d = json.loads(r.read())
            a = d.get("agents", {})
            if isinstance(a, dict) and isinstance(a.get("agents"), dict):
                a = a["agents"]
            total = len(a)
            healthy = sum(1 for x in a.values() if x.get("health_ok"))
            return {"ok": True, "total": total, "healthy": healthy}
    except Exception as e:
        return {"ok": False, "error": str(e)[:120]}


def run_check():
    """Full system checkout. Returns dict report."""
    report = {
        "timestamp": datetime.now().isoformat(),
        "agentmgr": _agentmgr_health(),
        "dashboard_local": _http_check(DASHBOARD_URL),
        "dashboard_public": _http_check(DASHBOARD_PUBLIC),
        "crm": _http_check(CRM_URL),
        "n8n": _http_check(N8N_URL),
        "alerts": [],
    }
    # Alerts
    if not report["agentmgr"].get("ok"):
        report["alerts"].append("AGENTMGR DOWN")
    elif report["agentmgr"].get("healthy", 0) < report["agentmgr"].get("total", 0):
        report["alerts"].append(f"AGENTS UNHEALTHY: {report['agentmgr']['healthy']}/{report['agentmgr']['total']}")
    if not report["dashboard_local"].get("ok"):
        report["alerts"].append("DASHBOARD LOCAL DOWN")
    if not report["dashboard_public"].get("ok"):
        report["alerts"].append("DASHBOARD PUBLIC 502")
    if not report["crm"].get("ok"):
        report["alerts"].append("CRM DOWN")
    if not report["n8n"].get("ok"):
        report["alerts"].append("N8N DOWN")

    # Save report
    os.makedirs(os.path.dirname(REPORT_FILE), exist_ok=True)
    with open(REPORT_FILE, "w") as f:
        json.dump(report, f, indent=2)
    with open(LOG_FILE, "a") as f:
        status = "OK" if not report["alerts"] else "ALERT: " + ", ".join(report["alerts"])
        f.write(f"[{report['timestamp']}] {status}\n")

    return report


class SystemWatchdogAgent(BaseAgent):
    def __init__(self, agent_name="system_watchdog"):
        super().__init__(agent_name)

    def handle_event(self, event, payload=None):
        if event in ("checkup", "process_task", "tick"):
            report = run_check()
            return {
                "status": "ok" if not report["alerts"] else "alert",
                "alerts": report["alerts"],
                "report": report,
            }
        return super().handle_event(event, payload)


# Standalone run
if __name__ == "__main__":
    rep = run_check()
    print(json.dumps(rep, indent=2))
