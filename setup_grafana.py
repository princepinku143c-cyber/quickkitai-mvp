#!/usr/bin/env python3
"""
QuickKitAI — Grafana Dashboard Setup
========================================
Creates/updates a Grafana dashboard with:
  - Agent status table (name, type, status, uptime)
  - Agent uptime bar gauge
  - Running/stopped/error counters
  - Link to Agent Manager

Grafana API: http://200.97.174.111:3030
Prometheus DS UID: bfsqzzzisi5fkb
"""

from __future__ import annotations

import json
import os
import sys
import urllib.request
import base64

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
GRAFANA_URL = "http://200.97.174.111:3030"
GRAFANA_USER = "admin"
GRAFANA_PASS = "admin123"
PROMETHEUS_DS_UID = "bfsqzzzisi5fkb"
AGENT_MANAGER_URL = "http://200.97.174.111:8087"
OPS_DASHBOARD_URL = "http://200.97.174.111:8086"

AUTH = base64.b64encode(f"{GRAFANA_USER}:{GRAFANA_PASS}".encode()).decode()

def grafana_api(method: str, path: str, data: dict | None = None) -> dict | None:
    """Call Grafana HTTP API."""
    url = f"{GRAFANA_URL}/api{path}"
    headers = {
        "Authorization": f"Basic {AUTH}",
        "Content-Type": "application/json",
    }
    req = urllib.request.Request(url, method=method, headers=headers)
    if data:
        req.data = json.dumps(data).encode()
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            body = r.read().decode()
            if body:
                return json.loads(body)
            return {"status": "ok"}
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        return {"error": f"HTTP {e.code}: {body[:500]}"}
    except Exception as e:
        return {"error": str(e)}

def check_grafana():
    """Verify Grafana is accessible."""
    result = grafana_api("GET", "/health")
    if result:
        print(f"[Grafana] Connected: {result.get('database', 'ok')}")
        return True
    print("[Grafana] Failed to connect!")
    return False

def create_agent_dashboard():
    """Create the agent management dashboard in Grafana."""
    
    dashboard = {
        "dashboard": {
            "id": None,
            "uid": "quickkitai-agent-manager",
            "title": "QuickKitAI Agent Manager",
            "tags": ["quickkitai", "agents", "quickkitai-mvp"],
            "timezone": "browser",
            "editable": True,
            "refresh": "10s",
            "schemaVersion": 38,
            "version": 1,
            "panels": [
                # ── Row: Overview ──
                {
                    "id": 1,
                    "type": "row",
                    "title": "Agent Overview",
                    "collapsed": False,
                    "gridPos": {"h": 1, "w": 24, "x": 0, "y": 0},
                },
                # ── Stat: Total Agents ──
                {
                    "id": 2,
                    "type": "stat",
                    "title": "Total Agents",
                    "gridPos": {"h": 4, "w": 4, "x": 0, "y": 1},
                    "options": {
                        "colorMode": "none",
                        "graphMode": "none",
                        "justifyMode": "center",
                        "orientation": "auto",
                        "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
                        "textMode": "auto",
                    },
                    "fieldConfig": {
                        "defaults": {
                            "color": {"mode": "fixed", "fixedColor": "blue"},
                            "mappings": [],
                            "thresholds": {"mode": "absolute", "steps": [{"color": "blue", "value": None}]},
                            "unit": "none",
                        },
                        "overrides": [],
                    },
                    "targets": [
                        {
                            "expr": "count(quickkitai_agent_status)",
                            "legendFormat": "Total Agents",
                            "refId": "A",
                        }
                    ],
                    "datasource": {"uid": PROMETHEUS_DS_UID, "type": "prometheus"},
                },
                # ── Stat: Running Agents ──
                {
                    "id": 3,
                    "type": "stat",
                    "title": "Running",
                    "gridPos": {"h": 4, "w": 4, "x": 4, "y": 1},
                    "options": {
                        "colorMode": "none",
                        "graphMode": "none",
                        "justifyMode": "center",
                        "orientation": "auto",
                        "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
                        "textMode": "auto",
                    },
                    "fieldConfig": {
                        "defaults": {
                            "color": {"mode": "fixed", "fixedColor": "green"},
                            "mappings": [],
                            "thresholds": {"mode": "absolute", "steps": [
                                {"color": "red", "value": None},
                                {"color": "green", "value": 1},
                            ]},
                            "unit": "none",
                        },
                        "overrides": [],
                    },
                    "targets": [
                        {
                            "expr": "count(quickkitai_agent_status == 1)",
                            "legendFormat": "Running",
                            "refId": "A",
                        }
                    ],
                    "datasource": {"uid": PROMETHEUS_DS_UID, "type": "prometheus"},
                },
                # ── Stat: Stopped Agents ──
                {
                    "id": 4,
                    "type": "stat",
                    "title": "Stopped",
                    "gridPos": {"h": 4, "w": 4, "x": 8, "y": 1},
                    "options": {
                        "colorMode": "none",
                        "graphMode": "none",
                        "justifyMode": "center",
                        "orientation": "auto",
                        "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
                        "textMode": "auto",
                    },
                    "fieldConfig": {
                        "defaults": {
                            "color": {"mode": "fixed", "fixedColor": "orange"},
                            "mappings": [],
                            "thresholds": {"mode": "absolute", "steps": [
                                {"color": "green", "value": None},
                                {"color": "orange", "value": 1},
                            ]},
                            "unit": "none",
                        },
                        "overrides": [],
                    },
                    "targets": [
                        {
                            "expr": "count(quickkitai_agent_status == 0) - count(quickkitai_agent_errors_total > 0)",
                            "legendFormat": "Stopped",
                            "refId": "A",
                        }
                    ],
                    "datasource": {"uid": PROMETHEUS_DS_UID, "type": "prometheus"},
                },
                # ── Stat: Agents With Errors ──
                {
                    "id": 5,
                    "type": "stat",
                    "title": "With Errors",
                    "gridPos": {"h": 4, "w": 4, "x": 12, "y": 1},
                    "options": {
                        "colorMode": "none",
                        "graphMode": "none",
                        "justifyMode": "center",
                        "orientation": "auto",
                        "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
                        "textMode": "auto",
                    },
                    "fieldConfig": {
                        "defaults": {
                            "color": {"mode": "fixed", "fixedColor": "red"},
                            "mappings": [],
                            "thresholds": {"mode": "absolute", "steps": [
                                {"color": "green", "value": None},
                                {"color": "red", "value": 1},
                            ]},
                            "unit": "none",
                        },
                        "overrides": [],
                    },
                    "targets": [
                        {
                            "expr": "count(quickkitai_agent_errors_total > 0)",
                            "legendFormat": "With Errors",
                            "refId": "A",
                        }
                    ],
                    "datasource": {"uid": PROMETHEUS_DS_UID, "type": "prometheus"},
                },
                # ── Stat: Total Errors ──
                {
                    "id": 6,
                    "type": "stat",
                    "title": "Total Errors",
                    "gridPos": {"h": 4, "w": 4, "x": 16, "y": 1},
                    "options": {
                        "colorMode": "none",
                        "graphMode": "none",
                        "justifyMode": "center",
                        "orientation": "auto",
                        "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
                        "textMode": "auto",
                    },
                    "fieldConfig": {
                        "defaults": {
                            "color": {"mode": "palette-classic"},
                            "mappings": [],
                            "thresholds": {"mode": "absolute", "steps": [
                                {"color": "green", "value": None},
                                {"color": "red", "value": 1},
                            ]},
                            "unit": "none",
                        },
                        "overrides": [],
                    },
                    "targets": [
                        {
                            "expr": "sum(quickkitai_agent_errors_total)",
                            "legendFormat": "Total Errors",
                            "refId": "A",
                        }
                    ],
                    "datasource": {"uid": PROMETHEUS_DS_UID, "type": "prometheus"},
                },
                # ── Row: Agent Status Table ──
                {
                    "id": 7,
                    "type": "row",
                    "title": "Agent Status Table",
                    "collapsed": False,
                    "gridPos": {"h": 1, "w": 24, "x": 0, "y": 5},
                },
                # ── Table: Agent Status ──
                {
                    "id": 8,
                    "type": "table",
                    "title": "Agent Status",
                    "gridPos": {"h": 10, "w": 12, "x": 0, "y": 6},
                    "options": {
                        "sortBy": [{"displayName": "Status", "desc": False}],
                    },
                    "fieldConfig": {
                        "defaults": {
                            "color": {"mode": "thresholds"},
                            "custom": {
                                "align": "auto",
                                "cellOptions": {"type": "auto"},
                                "inspect": False,
                            },
                            "mappings": [
                                {
                                    "type": "value",
                                    "options": {
                                        "1": {"color": "green", "text": "Running"},
                                        "0": {"color": "red", "text": "Stopped"},
                                    },
                                }
                            ],
                            "thresholds": {
                                "mode": "absolute",
                                "steps": [
                                    {"color": "red", "value": None},
                                    {"color": "green", "value": 1},
                                ],
                            },
                            "unit": "none",
                        },
                        "overrides": [
                            {
                                "matcher": {"id": "byName", "options": "Status"},
                                "properties": [
                                    {"id": "custom.cellOptions", "value": {"type": "color-text"}},
                                    {"id": "mappings", "value": [
                                        {"type": "value", "options": {"1": {"color": "green", "text": "Running"}, "0": {"color": "red", "text": "Stopped"}}}
                                    ]},
                                ],
                            },
                            {
                                "matcher": {"id": "byName", "options": "Uptime"},
                                "properties": [
                                    {"id": "unit", "value": "s"},
                                ],
                            },
                            {
                                "matcher": {"id": "byName", "options": "Errors"},
                                "properties": [
                                    {"id": "custom.cellOptions", "value": {"type": "color-number"}},
                                    {"id": "thresholds", "value": {
                                        "mode": "absolute",
                                        "steps": [
                                            {"color": "green", "value": None},
                                            {"color": "red", "value": 1},
                                        ],
                                    }},
                                ],
                            },
                        ],
                    },
                    "transformations": [
                        {
                            "id": "organize",
                            "options": {
                                "excludeByName": {},
                                "indexByName": {
                                    "Time": 0,
                                    "Name": 1,
                                    "Type": 2,
                                    "Status": 3,
                                    "Uptime": 4,
                                    "Errors": 5,
                                },
                                "renameByName": {
                                    "Value #A": "Status",
                                    "Value #B": "Uptime",
                                    "Value #C": "Errors",
                                    "metric": "Name",
                                },
                            },
                        }
                    ],
                    "targets": [
                        {
                            "expr": 'quickkitai_agent_status',
                            "format": "table",
                            "instant": True,
                            "legendFormat": "Status",
                            "refId": "A",
                        },
                        {
                            "expr": 'quickkitai_agent_uptime_seconds',
                            "format": "table",
                            "instant": True,
                            "legendFormat": "Uptime",
                            "refId": "B",
                        },
                        {
                            "expr": 'quickkitai_agent_errors_total',
                            "format": "table",
                            "instant": True,
                            "legendFormat": "Errors",
                            "refId": "C",
                        },
                    ],
                    "datasource": {"uid": PROMETHEUS_DS_UID, "type": "prometheus"},
                },
                # ── Bar Gauge: Agent Uptime ──
                {
                    "id": 9,
                    "type": "bargauge",
                    "title": "Agent Uptime",
                    "gridPos": {"h": 10, "w": 12, "x": 12, "y": 6},
                    "options": {
                        "displayMode": "gradient",
                        "orientation": "horizontal",
                        "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
                        "showUnfilled": True,
                        "minVizHeight": 10,
                        "minVizWidth": 0,
                    },
                    "fieldConfig": {
                        "defaults": {
                            "color": {"mode": "thresholds"},
                            "mappings": [],
                            "thresholds": {
                                "mode": "absolute",
                                "steps": [
                                    {"color": "red", "value": None},
                                    {"color": "orange", "value": 60},
                                    {"color": "yellow", "value": 300},
                                    {"color": "green", "value": 900},
                                ],
                            },
                            "unit": "s",
                            "min": 0,
                        },
                        "overrides": [],
                    },
                    "targets": [
                        {
                            "expr": "quickkitai_agent_uptime_seconds",
                            "legendFormat": "{{name}}",
                            "refId": "A",
                        }
                    ],
                    "datasource": {"uid": PROMETHEUS_DS_UID, "type": "prometheus"},
                },
                # ── Row: Agent Errors ──
                {
                    "id": 10,
                    "type": "row",
                    "title": "Error Tracking",
                    "collapsed": False,
                    "gridPos": {"h": 1, "w": 24, "x": 0, "y": 16},
                },
                # ── Bar Chart: Errors per Agent ──
                {
                    "id": 11,
                    "type": "barchart",
                    "title": "Errors per Agent",
                    "gridPos": {"h": 8, "w": 12, "x": 0, "y": 17},
                    "options": {
                        "orientation": "horizontal",
                        "groupWidth": 0.7,
                        "barWidth": 0.9,
                        "showValue": "auto",
                        "legend": {"displayMode": "hidden", "placement": "bottom", "showLegend": False},
                    },
                    "fieldConfig": {
                        "defaults": {
                            "color": {"mode": "palette-classic"},
                            "mappings": [],
                            "thresholds": {"mode": "absolute", "steps": [
                                {"color": "green", "value": None},
                                {"color": "red", "value": 1},
                            ]},
                            "unit": "none",
                            "min": 0,
                        },
                        "overrides": [],
                    },
                    "targets": [
                        {
                            "expr": "quickkitai_agent_errors_total",
                            "legendFormat": "{{name}}",
                            "refId": "A",
                        }
                    ],
                    "datasource": {"uid": PROMETHEUS_DS_UID, "type": "prometheus"},
                },
                # ── Health Gauge ──
                {
                    "id": 12,
                    "type": "bargauge",
                    "title": "Agent Health",
                    "gridPos": {"h": 8, "w": 12, "x": 12, "y": 17},
                    "options": {
                        "displayMode": "gradient",
                        "orientation": "horizontal",
                        "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
                        "showUnfilled": True,
                        "minVizHeight": 10,
                        "minVizWidth": 0,
                    },
                    "fieldConfig": {
                        "defaults": {
                            "color": {"mode": "thresholds"},
                            "mappings": [
                                {
                                    "type": "value",
                                    "options": {
                                        "1": {"color": "green", "text": "Healthy"},
                                        "0": {"color": "red", "text": "Unhealthy"},
                                    },
                                }
                            ],
                            "thresholds": {
                                "mode": "absolute",
                                "steps": [
                                    {"color": "red", "value": None},
                                    {"color": "green", "value": 1},
                                ],
                            },
                            "unit": "none",
                            "min": 0,
                            "max": 1,
                        },
                        "overrides": [],
                    },
                    "targets": [
                        {
                            "expr": "quickkitai_agent_health_ok",
                            "legendFormat": "{{name}}",
                            "refId": "A",
                        }
                    ],
                    "datasource": {"uid": PROMETHEUS_DS_UID, "type": "prometheus"},
                },
                # ── Row: Links ──
                {
                    "id": 13,
                    "type": "row",
                    "title": "Quick Links",
                    "collapsed": False,
                    "gridPos": {"h": 1, "w": 24, "x": 0, "y": 25},
                },
                # ── Text: Links ──
                {
                    "id": 14,
                    "type": "text",
                    "title": "System Links",
                    "gridPos": {"h": 3, "w": 24, "x": 0, "y": 26},
                    "options": {
                        "mode": "html",
                        "content": f"""
<div style="display:flex; gap:16px; flex-wrap:wrap; align-items:center; padding:8px;">
    <a href="{AGENT_MANAGER_URL}" target="_blank" style="padding:8px 16px; background:#1f2a3f; border:1px solid #30363d; border-radius:6px; color:#58a6ff; text-decoration:none; font-size:13px;">
        🔧 Agent Manager API
    </a>
    <a href="{OPS_DASHBOARD_URL}" target="_blank" style="padding:8px 16px; background:#1f2a3f; border:1px solid #30363d; border-radius:6px; color:#58a6ff; text-decoration:none; font-size:13px;">
        ⚡ Ops Dashboard
    </a>
    <span style="color:#8b949e; font-size:13px;">
        Prometheus DS: {PROMETHEUS_DS_UID} · Agent Manager exposes /metrics at {AGENT_MANAGER_URL}/metrics
    </span>
</div>
""",
                    },
                    "transparent": True,
                },
            ],
            "links": [
                {"title": "Agent Manager API", "url": f"{AGENT_MANAGER_URL}/", "type": "link"},
                {"title": "Ops Dashboard", "url": OPS_DASHBOARD_URL, "type": "link"},
                {"title": "Prometheus", "url": f"http://200.97.174.111:9090", "type": "link"},
            ],
            "time": {"from": "now-30m", "to": "now"},
        },
        "overwrite": True,
    }

    result = grafana_api("POST", "/dashboards/db", dashboard)
    if result and "uid" in result:
        print(f"[Grafana] Dashboard created/updated: {GRAFANA_URL}/d/{result['uid']}")
        print(f"[Grafana] UID: {result['uid']}, Version: {result.get('version', 1)}")
        return True
    else:
        print(f"[Grafana] Failed to create dashboard: {result}")
        return False


def main():
    print("=" * 60)
    print("QuickKitAI Grafana Dashboard Setup")
    print("=" * 60)

    # 1. Check Grafana
    print("\n[1] Checking Grafana connection...")
    if not check_grafana():
        print("[!] Cannot proceed - Grafana unreachable")
        sys.exit(1)

    # 2. Create agent dashboard
    print("\n[2] Creating agent management dashboard...")
    create_agent_dashboard()

    # 3. Verify datasource
    print("\n[3] Checking Prometheus datasource...")
    ds_result = grafana_api("GET", f"/datasources/uid/{PROMETHEUS_DS_UID}")
    if ds_result and "uid" in ds_result:
        print(f"[Grafana] Prometheus datasource found: {ds_result.get('name', 'prometheus')} (UID: {ds_result.get('uid')})")
    else:
        print(f"[Grafana] Prometheus datasource check: {ds_result}")

    print("\n" + "=" * 60)
    print("Grafana setup complete!")
    print(f"Dashboard: {GRAFANA_URL}/d/quickkitai-agent-manager")
    print("=" * 60)


if __name__ == "__main__":
    main()
