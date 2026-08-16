#!/usr/bin/env python3
"""
QuickKitAI — Observability Dashboard (Level 8)
================================================
Real-time system monitoring dashboard with:
  - Agent status overview
  - Event timeline & metrics
  - System health / memory / rate info
  - Approval queue status
  - Audit log viewer
  - Auto-refresh with SSE-like behavior
"""

import json
import logging
import os
import sys
import time
import threading
from datetime import datetime, timezone
from pathlib import Path
from functools import wraps

# Allow running standalone or imported
try:
    from flask import Flask, jsonify, render_template_string, request, Response
except ImportError as exc:
    raise RuntimeError(
        "Flask is required. Install project dependencies in .venv before starting "
        "dashboard_server.py; runtime auto-install is intentionally disabled."
    ) from exc

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
LOG_DIR = BASE_DIR / "logs"
SECURITY_DIR = DATA_DIR / "security"

sys.path.insert(0, str(BASE_DIR))
from agents.agent_registry import agent_registry
from agents.agent_monitor import AgentMonitor
from agents.agent_memory import AgentMemory
from agents.task_queue import task_queue
from agents.swarm_coordinator import register_default_agents
from agents.security import query_audit_log, rbac, rate_limiter, api_keys

# Initialize
register_default_agents()
monitor = AgentMonitor()
memory = AgentMemory()

# ---------------------------------------------------------------------------
# Flask app
# ---------------------------------------------------------------------------
app = Flask(__name__)

# Metrics cache
_metrics_cache = {}
_cache_lock = threading.Lock()


# ── Helper: system stats ──────────────────────────────────────────────
def collect_metrics() -> dict:
    """Collect all system metrics at once."""
    global _metrics_cache
    with _cache_lock:
        try:
            agents = agent_registry.list_agents()

            # Agent stats
            agent_stats = {}
            for name, info in agents.items():
                agent_stats[name] = {
                    "status": info.get("status", "unknown"),
                    "total_tasks": info.get("total_tasks", 0),
                    "successful": info.get("successful_tasks", 0),
                    "failed": info.get("failed_tasks", 0),
                    "avg_duration_ms": round(info.get("avg_duration_ms", 0), 1),
                    "queue": info.get("queue_length", 0),
                }

            # Queue overview
            queue_info = {}
            try:
                queue_info = task_queue.get_queue_length()
            except Exception:
                queue_info = {"error": "unavailable"}

            # Security health
            security = {
                "rbac": rbac.health(),
                "rate_limiter": rate_limiter.health(),
                "api_keys": api_keys.health(),
            }

            # Monitor stats
            monitor_stats = monitor.get_stats() if hasattr(monitor, 'get_stats') else {}

            # Recent audit events
            recent_audit = query_audit_log(limit=20)

            # Pending approvals
            approval_count = 0
            try:
                from agents.approval_system import approval_system
                approval_count = approval_system.count_pending()
            except Exception:
                pass

            # Memory health
            mem_health = {"memory": "available"}

            metrics = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "agents": agent_stats,
                "total_agents": len(agent_stats),
                "active_agents": sum(1 for a in agent_stats.values() if a["status"] == "healthy"),
                "queue": queue_info,
                "security": security,
                "monitor": monitor_stats,
                "approvals_pending": approval_count,
                "recent_audit": recent_audit,
                "memory": mem_health,
            }
            _metrics_cache = metrics
            return metrics
        except Exception as e:
            return {"error": str(e), "timestamp": datetime.now(timezone.utc).isoformat()}


# ── API Routes ────────────────────────────────────────────────────────
@app.route("/api/metrics")
def api_metrics():
    """JSON metrics endpoint."""
    return jsonify(collect_metrics())


@app.route("/api/agents")
def api_agents():
    """Agent list with details."""
    agents = agent_registry.list_agents()
    return jsonify(agents)


@app.route("/api/audit")
def api_audit():
    """Audit log query."""
    action = request.args.get("action", "")
    entity = request.args.get("entity", "")
    limit = int(request.args.get("limit", 50))
    entries = query_audit_log(action_filter=action, entity_filter=entity, limit=limit)
    return jsonify(entries)


@app.route("/api/queue")
def api_queue():
    """Queue status."""
    try:
        q = task_queue.get_queue_length()
        return jsonify(q)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/approvals")
def api_approvals():
    """Pending approvals."""
    try:
        from agents.approval_system import approval_system
        pending = approval_system.list_pending()
        return jsonify({"count": len(pending), "items": pending})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ── Main Dashboard Page ──────────────────────────────────────────────
DASHBOARD_HTML = r"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>QuickKitAI Dashboard</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #0d1117;
            color: #c9d1d9;
            padding: 20px;
        }
        .header {
            display: flex; justify-content: space-between; align-items: center;
            margin-bottom: 24px; padding-bottom: 16px;
            border-bottom: 1px solid #30363d;
        }
        .header h1 { font-size: 24px; color: #58a6ff; }
        .header .ts { color: #8b949e; font-size: 13px; }
        .header .status-badge {
            padding: 4px 12px; border-radius: 12px;
            background: #238636; color: #fff; font-size: 13px;
        }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 16px; margin-bottom: 24px; }
        .card {
            background: #161b22; border: 1px solid #30363d; border-radius: 8px;
            padding: 16px;
        }
        .card h3 { font-size: 14px; color: #8b949e; margin-bottom: 12px; text-transform: uppercase; letter-spacing: 0.5px; }
        .stat-row { display: flex; justify-content: space-between; padding: 4px 0; font-size: 14px; }
        .stat-row .label { color: #8b949e; }
        .stat-row .value { color: #c9d1d9; font-weight: 500; }
        .agent-card {
            background: #161b22; border: 1px solid #30363d; border-radius: 8px;
            padding: 12px; margin-bottom: 8px;
        }
        .agent-card .name { font-weight: 600; font-size: 15px; }
        .agent-card .status { float: right; font-size: 12px; padding: 2px 8px; border-radius: 10px; }
        .status-ok { background: #238636; color: white; }
        .status-busy { background: #d29922; color: white; }
        .status-idle { background: #30363d; color: #8b949e; }
        .status-error { background: #da3633; color: white; }
        .agent-card .stats { margin-top: 8px; font-size: 13px; color: #8b949e; }
        .audit-list { max-height: 300px; overflow-y: auto; font-size: 12px; }
        .audit-item { padding: 4px 0; border-bottom: 1px solid #21262d; }
        .audit-item .act { color: #58a6ff; }
        .audit-item .ent { color: #a5d6ff; }
        .audit-item .tsm { color: #484f58; font-size: 11px; }
        .badge { display: inline-block; padding: 1px 6px; border-radius: 8px; font-size: 11px; }
        .badge-approval { background: #d29922; color: #000; }
        .updating { opacity: 0.6; transition: opacity 0.3s; }
        .refresh-btn {
            background: #21262d; border: 1px solid #30363d; color: #c9d1d9;
            padding: 6px 16px; border-radius: 6px; cursor: pointer; font-size: 13px;
        }
        .refresh-btn:hover { background: #30363d; }
        .two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
        @media (max-width: 768px) { .two-col { grid-template-columns: 1fr; } }
    </style>
</head>
<body>
    <div class="header">
        <div>
            <h1>⚡ QuickKitAI System Dashboard</h1>
            <div class="ts" id="timestamp">Loading...</div>
        </div>
        <div>
            <span class="status-badge" id="statusBadge">● OPERATIONAL</span>
            <button class="refresh-btn" onclick="refresh()">⟳ Refresh</button>
        </div>
    </div>

    <!-- Top-level Stats -->
    <div class="grid" id="statCards">
        <div class="card"><h3>🤖 Agents</h3><div id="agentCount" class="stat-row"><span class="label">Active/Total</span><span class="value">-</span></div></div>
        <div class="card"><h3>✅ Approvals</h3><div id="approvalCount" class="stat-row"><span class="label">Pending</span><span class="value">-</span></div></div>
        <div class="card"><h3>🔑 API Keys</h3><div id="keyCount" class="stat-row"><span class="label">Active/Total</span><span class="value">-</span></div></div>
        <div class="card"><h3>📋 Audit</h3><div id="auditCount" class="stat-row"><span class="label">Recent Events</span><span class="value">-</span></div></div>
    </div>

    <div class="two-col">
        <!-- Agent Details -->
        <div class="card">
            <h3>Agent Status</h3>
            <div id="agentList"></div>
        </div>

        <!-- Recent Audit -->
        <div class="card">
            <h3>Recent Audit Events</h3>
            <div class="audit-list" id="auditList"></div>
        </div>
    </div>

    <script>
        let updating = false;

        async function refresh() {
            if (updating) return;
            updating = true;
            document.body.classList.add('updating');

            try {
                const r = await fetch('/api/metrics');
                const d = await r.json();

                // Timestamp
                const ts = new Date(d.timestamp).toLocaleString();
                document.getElementById('timestamp').textContent = 'Last updated: ' + ts;

                // Status badge
                const badge = document.getElementById('statusBadge');
                const hasErrors = Object.values(d.agents || {}).some(a => a.status === 'error' || a.failed > 0);
                badge.textContent = hasErrors ? '⚠ HAS ERRORS' : '● OPERATIONAL';
                badge.style.background = hasErrors ? '#da3633' : '#238636';

                // Agent count
                const total = d.total_agents || 0;
                const active = d.active_agents || 0;
                document.getElementById('agentCount').innerHTML = '<span class="label">Active/Total</span><span class="value">' + active + '/' + total + '</span>';

                // Approvals
                document.getElementById('approvalCount').innerHTML = '<span class="label">Pending</span><span class="value">' + (d.approvals_pending || 0) + '</span>';

                // Keys
                const keys = d.security?.api_keys || {};
                document.getElementById('keyCount').innerHTML = '<span class="label">Active/Total</span><span class="value">' + (keys.active_keys || 0)+'/'+(keys.total_keys||0)+'</span>';

                // Audit count
                document.getElementById('auditCount').innerHTML = '<span class="label">Recent Events</span><span class="value">' + (d.recent_audit?.length || 0)+'</span>';

                // Agent list
                const agentList = document.getElementById('agentList');
                agentList.innerHTML = '';
                for (const [name, info] of Object.entries(d.agents || {})) {
                    const statusClass = info.status === 'healthy' || info.status === 'idle' ? 'status-ok' : info.status === 'busy' ? 'status-busy' : info.status === 'error' ? 'status-error' : 'status-idle';
                    const successPct = info.total_tasks > 0 ? (info.successful / info.total_tasks * 100).toFixed(0) : '-';
                    agentList.innerHTML += '<div class="agent-card"><div><span class="name">' + name + '</span><span class="status ' + statusClass + '">' + info.status + '</span></div><div class="stats">Tasks: ' + info.total_tasks + ' | ✅ ' + successPct + '% | ⏱ ' + info.avg_duration_ms + 'ms | ❌ ' + info.failed + '</div></div>';
                }

                // Audit list
                const auditList = document.getElementById('auditList');
                auditList.innerHTML = '';
                for (const entry of (d.recent_audit || []).slice(0, 15)) {
                    const ts = entry.timestamp ? new Date(entry.timestamp).toLocaleTimeString() : '';
                    auditList.innerHTML += '<div class="audit-item"><span class="tsm">' + ts + '</span> <span class="act">' + entry.action + '</span> <span class="ent">' + entry.entity + '</span></div>';
                }

            } catch(e) {
                console.error(e);
            }

            document.body.classList.remove('updating');
            updating = false;
        }

        // Auto-refresh every 10 seconds
        setInterval(refresh, 10000);
        refresh();
    </script>
</body>
</html>
"""


@app.route("/")
def dashboard():
    """Main dashboard page."""
    return render_template_string(DASHBOARD_HTML)


@app.route("/health")
def health():
    return jsonify({"status": "healthy", "service": "quickkitai-dashboard"})


# ── Main ──────────────────────────────────────────────────────────────
def main():
    port = int(os.environ.get("DASHBOARD_PORT", 8090))
    print(f"📊 QuickKitAI Dashboard → http://0.0.0.0:{port}")
    app.run(host="0.0.0.0", port=port, debug=False)


if __name__ == "__main__":
    main()
