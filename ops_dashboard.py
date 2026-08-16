#!/usr/bin/env python3
"""
QuickKitAI — Ops Dashboard (Level 8+)
========================================
Enhanced operations dashboard with:
  - All 14 agent cards with ON/OFF toggles
  - Agent status monitoring (running/stopped/error)
  - Start/Stop individual agents from the dashboard
  - Prometheus metrics display
  - Links to Grafana and Agent Manager
  - Auto-refresh agent status every 5 seconds

Port: 8086
"""

from __future__ import annotations

import json
import logging
import os
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

try:
    from flask import Flask, render_template_string, jsonify, request
except ImportError:
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "flask", "-q"])
    from flask import Flask, render_template_string, jsonify, request

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
AGENT_MANAGER_URL = os.environ.get("AGENT_MANAGER_URL", "http://localhost:8087")
GRAFANA_URL = os.environ.get("GRAFANA_URL", "http://200.97.174.111:3030")
PROMETHEUS_URL = os.environ.get("PROMETHEUS_URL", "http://200.97.174.111:9090")
WEBHOOK_URL = os.environ.get("WEBHOOK_URL", "http://200.97.174.111:9001")
VPS_HOST = "200.97.174.111"

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("ops_dashboard")

app = Flask(__name__)

# ---------------------------------------------------------------------------
# Agent Manager API Proxy
# ---------------------------------------------------------------------------
def _fetch_json(url: str, timeout: int = 5) -> Optional[dict]:
    """Fetch JSON from a URL with timeout."""
    try:
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except Exception as e:
        logger.warning("Failed to fetch %s: %s", url, e)
        return None

def _post_json(url: str, timeout: int = 5) -> Optional[dict]:
    """POST to a URL with timeout."""
    try:
        req = urllib.request.Request(url, method="POST", data=b"{}", headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except Exception as e:
        logger.warning("Failed to POST %s: %s", url, e)
        return None

# ---------------------------------------------------------------------------
# API Routes
# ---------------------------------------------------------------------------
@app.route("/api/agents")
def api_agents():
    """Proxy to agent manager."""
    data = _fetch_json(f"{AGENT_MANAGER_URL}/api/agents")
    if data:
        return jsonify(data)
    return jsonify({"error": "Agent Manager unreachable", "agents": {}, "total": 0, "running": 0, "stopped": 0, "error": 0})

@app.route("/api/agents/<name>/start", methods=["POST"])
def api_start_agent(name: str):
    """Start an agent via manager."""
    data = _post_json(f"{AGENT_MANAGER_URL}/api/agents/{name}/start")
    if data:
        return jsonify(data)
    return jsonify({"success": False, "error": "Agent Manager unreachable"}), 502

@app.route("/api/agents/<name>/stop", methods=["POST"])
def api_stop_agent(name: str):
    """Stop an agent via manager."""
    data = _post_json(f"{AGENT_MANAGER_URL}/api/agents/{name}/stop")
    if data:
        return jsonify(data)
    return jsonify({"success": False, "error": "Agent Manager unreachable"}), 502

@app.route("/api/metrics")
def api_metrics():
    """Proxy to agent manager metrics."""
    try:
        req = urllib.request.Request(f"{AGENT_MANAGER_URL}/metrics")
        with urllib.request.urlopen(req, timeout=5) as r:
            metrics_text = r.read().decode()
        return jsonify({"metrics": metrics_text, "success": True})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route("/api/grafana-link")
def api_grafana_link():
    """Return Grafana URLs."""
    return jsonify({
        "grafana": GRAFANA_URL,
        "prometheus": PROMETHEUS_URL,
        "agent_manager": AGENT_MANAGER_URL,
        "webhook": WEBHOOK_URL,
    })

# ---------------------------------------------------------------------------
# Dashboard HTML
# ---------------------------------------------------------------------------
DASHBOARD_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>QuickKitAI Ops Dashboard</title>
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
            flex-wrap: wrap; gap: 10px;
        }
        .header h1 { font-size: 24px; color: #58a6ff; }
        .header .ts { color: #8b949e; font-size: 13px; }
        .header .status-badge {
            padding: 4px 12px; border-radius: 12px;
            font-size: 13px; display: inline-block;
        }
        .badge-ok { background: #238636; color: #fff; }
        .badge-warn { background: #d29922; color: #000; }
        .badge-err { background: #da3633; color: #fff; }
        .grid { display: grid; gap: 16px; }
        .agent-grid {
            grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
        }
        .stats-grid {
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            margin-bottom: 24px;
        }
        .card {
            background: #161b22; border: 1px solid #30363d; border-radius: 8px;
            padding: 16px;
        }
        .stat-card {
            text-align: center;
        }
        .stat-card .value {
            font-size: 28px; font-weight: bold; color: #58a6ff;
        }
        .stat-card .label {
            font-size: 12px; color: #8b949e; text-transform: uppercase;
        }
        .agent-card {
            background: #161b22; border: 1px solid #30363d; border-radius: 8px;
            padding: 14px; transition: border-color 0.3s;
        }
        .agent-card.running { border-color: #238636; }
        .agent-card.stopped { border-color: #30363d; }
        .agent-card.error { border-color: #da3633; }
        .agent-card .top {
            display: flex; justify-content: space-between; align-items: center;
            margin-bottom: 8px;
        }
        .agent-card .name {
            font-weight: 600; font-size: 15px;
        }
        .agent-card .type-badge {
            font-size: 10px; padding: 2px 8px; border-radius: 10px;
            background: #1f2a3f; color: #8b949e; margin-left: 6px;
        }
        .agent-card .status-dot {
            display: inline-block; width: 10px; height: 10px;
            border-radius: 50%; margin-right: 6px;
        }
        .dot-running { background: #3fb950; box-shadow: 0 0 8px rgba(63,185,80,0.5); }
        .dot-stopped { background: #484f58; }
        .dot-error { background: #f85149; box-shadow: 0 0 8px rgba(248,81,73,0.5); }
        .agent-card .controls {
            display: flex; gap: 6px; margin-top: 10px;
        }
        .btn {
            padding: 6px 14px; border-radius: 6px; border: 1px solid #30363d;
            background: #21262d; color: #c9d1d9; cursor: pointer;
            font-size: 12px; font-weight: 500; transition: all 0.2s;
        }
        .btn:hover { background: #30363d; }
        .btn-start { border-color: #238636; color: #3fb950; }
        .btn-start:hover { background: #238636; color: #fff; }
        .btn-stop { border-color: #da3633; color: #f85149; }
        .btn-stop:hover { background: #da3633; color: #fff; }
        .btn-stop[disabled], .btn-start[disabled] {
            opacity: 0.4; cursor: not-allowed;
        }
        .agent-card .details {
            font-size: 12px; color: #8b949e; margin-top: 6px;
            display: flex; flex-wrap: wrap; gap: 10px;
        }
        .agent-card .details span { white-space: nowrap; }
        .agent-card .desc {
            font-size: 12px; color: #8b949e; margin-top: 4px;
        }
        .btn-row {
            display: flex; gap: 8px; align-items: center; flex-wrap: wrap;
        }
        .refresh-btn {
            background: #21262d; border: 1px solid #30363d; color: #c9d1d9;
            padding: 6px 16px; border-radius: 6px; cursor: pointer; font-size: 13px;
        }
        .refresh-btn:hover { background: #30363d; }
        .link-row {
            display: flex; gap: 10px; margin: 16px 0; flex-wrap: wrap;
        }
        .link-btn {
            padding: 8px 16px; border-radius: 6px; border: 1px solid #30363d;
            background: #1f2a3f; color: #58a6ff; text-decoration: none;
            font-size: 13px; transition: all 0.2s;
        }
        .link-btn:hover { background: #1f3460; }
        .prometheus-box {
            background: #0d1117; border: 1px solid #30363d; border-radius: 6px;
            padding: 12px; font-family: monospace; font-size: 12px;
            overflow-x: auto; max-height: 200px; overflow-y: auto;
            margin-top: 8px; white-space: pre;
        }
        .toast {
            position: fixed; bottom: 20px; right: 20px;
            background: #238636; color: #fff; padding: 10px 20px;
            border-radius: 8px; font-size: 14px;
            opacity: 0; transition: opacity 0.3s; z-index: 999;
        }
        .toast.error { background: #da3633; }
        .toast.show { opacity: 1; }
        footer {
            margin-top: 24px; padding-top: 16px; border-top: 1px solid #30363d;
            text-align: center; font-size: 12px; color: #484f58;
        }
    </style>
</head>
<body>
    <div class="header">
        <div>
            <h1>⚡ QuickKitAI Agent Manager</h1>
            <div class="ts" id="timestamp">Loading...</div>
        </div>
        <div class="btn-row">
            <span id="statusBadge" class="status-badge badge-ok">● OPERATIONAL</span>
            <button class="refresh-btn" onclick="refreshAll()">⟳ Refresh</button>
        </div>
    </div>

    <!-- Stats row -->
    <div class="grid stats-grid" id="statsRow">
        <div class="card stat-card"><div class="value" id="statTotal">-</div><div class="label">Total Agents</div></div>
        <div class="card stat-card"><div class="value" id="statRunning" style="color:#3fb950;">-</div><div class="label">Running</div></div>
        <div class="card stat-card"><div class="value" id="statStopped" style="color:#484f58;">-</div><div class="label">Stopped</div></div>
        <div class="card stat-card"><div class="value" id="statError" style="color:#f85149;">-</div><div class="label">Errors</div></div>
    </div>

    <!-- External links -->
    <div class="link-row">
        <a href="{{ grafana_url }}" target="_blank" class="link-btn">📊 Grafana</a>
        <a href="{{ prometheus_url }}" target="_blank" class="link-btn">📈 Prometheus</a>
        <a href="{{ agent_manager_url }}" target="_blank" class="link-btn">🔧 Agent Manager API</a>
        <a href="{{ webhook_url }}" target="_blank" class="link-btn">🔗 Webhook Receiver</a>
        <a href="http://{{ vps_host }}:8089" target="_blank" class="link-btn">📊 Rank Dashboard</a>
        <button class="link-btn" onclick="showMetrics()">📋 View Metrics</button>
    </div>

    <!-- Agent cards -->
    <div class="grid agent-grid" id="agentGrid"></div>

    <!-- Metrics panel -->
    <div class="card" id="metricsPanel" style="display:none; margin-top: 16px;">
        <div class="top">
            <h3>📋 Prometheus Metrics</h3>
            <button class="btn" onclick="document.getElementById('metricsPanel').style.display='none'">✕ Close</button>
        </div>
        <div class="prometheus-box" id="metricsContent"></div>
    </div>

    <footer>
        QuickKitAI Ops Dashboard · Agent Manager v1.0.0 · Refreshing every 5s
    </footer>

    <div id="toast" class="toast"></div>

    <script>
        let agents = {};
        let updating = false;

        function showToast(msg, isError) {
            const t = document.getElementById('toast');
            t.textContent = msg;
            t.className = 'toast' + (isError ? ' error' : '');
            t.classList.add('show');
            setTimeout(() => t.classList.remove('show'), 3000);
        }

        async function apiCall(url, method) {
            try {
                const opts = { headers: {'Content-Type': 'application/json'} };
                if (method === 'POST') opts.method = 'POST';
                const r = await fetch(url, opts);
                return await r.json();
            } catch(e) {
                showToast('Connection error: ' + e.message, true);
                return null;
            }
        }

        async function refreshAll() {
            if (updating) return;
            updating = true;

            // Fetch agents
            const data = await apiCall('/api/agents', 'GET');
            if (data && data.agents) {
                agents = data.agents;
                renderAgents(data);
            } else {
                showToast('Failed to fetch agent data', true);
            }

            // Update timestamp
            if (data && data.timestamp) {
                document.getElementById('timestamp').textContent = 'Last updated: ' + new Date(data.timestamp).toLocaleString();
            }

            updating = false;
        }

        function renderAgents(data) {
            const agents = data.agents || {};
            const total = data.total || 0;
            const running = data.running || 0;
            const stopped = data.stopped || 0;
            const errorCount = data.error || 0;

            // Stats
            document.getElementById('statTotal').textContent = total;
            document.getElementById('statRunning').textContent = running;
            document.getElementById('statStopped').textContent = stopped;
            document.getElementById('statError').textContent = errorCount;

            // Badge
            const badge = document.getElementById('statusBadge');
            if (errorCount > 0) {
                badge.textContent = '⚠ ' + errorCount + ' ERRORS';
                badge.className = 'status-badge badge-err';
            } else if (running === 0) {
                badge.textContent = '● ALL STOPPED';
                badge.className = 'status-badge badge-warn';
            } else {
                badge.textContent = '● ' + running + '/' + total + ' RUNNING';
                badge.className = 'status-badge badge-ok';
            }

            // Agent grid
            const grid = document.getElementById('agentGrid');
            grid.innerHTML = '';

            const sortedNames = Object.keys(agents).sort();
            for (const name of sortedNames) {
                const info = agents[name];
                const status = info.status || 'stopped';
                const statusDot = 'dot-' + (status === 'running' ? 'running' : status === 'error' ? 'error' : 'stopped');
                const uptime = info.uptime_seconds || 0;
                const uptimeStr = uptime > 0 ? formatUptime(uptime) : '-';
                const healthOk = info.health_ok ? '✅' : '❌';
                const agentType = info.type || 'hermes';
                const description = info.description || '';
                const lastActive = info.last_active ? new Date(info.last_active).toLocaleString() : 'Never';

                const card = document.createElement('div');
                card.className = 'agent-card ' + status;
                card.id = 'card-' + name;

                card.innerHTML = `
                    <div class="top">
                        <div>
                            <span class="status-dot ${statusDot}"></span>
                            <span class="name">${name}</span>
                            <span class="type-badge">${agentType}</span>
                        </div>
                        <span style="font-size:12px;color:#8b949e;text-transform:uppercase;">${status}</span>
                    </div>
                    <div class="desc">${description}</div>
                    <div class="details">
                        <span>${healthOk} Health</span>
                        <span>🔄 ${uptimeStr}</span>
                        <span>🕐 ${lastActive}</span>
                        <span>⚠ ${info.error_count || 0} errors</span>
                    </div>
                    <div class="controls">
                        <button class="btn btn-start" onclick="startAgent('${name}')" ${status === 'running' ? 'disabled' : ''}>
                            ▶ Start
                        </button>
                        <button class="btn btn-stop" onclick="stopAgent('${name}')" ${status !== 'running' ? 'disabled' : ''}>
                            ⏹ Stop
                        </button>
                    </div>
                `;

                grid.appendChild(card);
            }
        }

        function formatUptime(seconds) {
            const d = Math.floor(seconds / 86400);
            const h = Math.floor((seconds % 86400) / 3600);
            const m = Math.floor((seconds % 3600) / 60);
            const s = seconds % 60;
            if (d > 0) return d + 'd ' + h + 'h';
            if (h > 0) return h + 'h ' + m + 'm';
            if (m > 0) return m + 'm ' + s + 's';
            return s + 's';
        }

        async function startAgent(name) {
            const result = await apiCall('/api/agents/' + name + '/start', 'POST');
            if (result && result.success) {
                showToast('✅ Started ' + name + (result.pid ? ' (PID: ' + result.pid + ')' : ''));
                refreshAll();
            } else {
                showToast('❌ Failed to start ' + name + ': ' + (result ? result.error : 'no response'), true);
            }
        }

        async function stopAgent(name) {
            const result = await apiCall('/api/agents/' + name + '/stop', 'POST');
            if (result && result.success) {
                showToast('⏹ Stopped ' + name);
                refreshAll();
            } else {
                showToast('❌ Failed to stop ' + name + ': ' + (result ? result.error : 'no response'), true);
            }
        }

        async function showMetrics() {
            const panel = document.getElementById('metricsPanel');
            const content = document.getElementById('metricsContent');

            if (panel.style.display === 'none' || !panel.style.display) {
                panel.style.display = 'block';
                content.textContent = 'Loading metrics...';
                const data = await apiCall('/api/metrics', 'GET');
                if (data && data.success) {
                    content.textContent = data.metrics;
                } else {
                    content.textContent = 'Failed to fetch metrics';
                }
            } else {
                panel.style.display = 'none';
            }
        }

        // Auto-refresh
        setInterval(refreshAll, 5000);
        refreshAll();
    </script>
</body>
</html>
"""

# ---------------------------------------------------------------------------
# Flask Routes
# ---------------------------------------------------------------------------
@app.route("/")
def dashboard():
    """Main dashboard page."""
    return render_template_string(
        DASHBOARD_HTML,
        grafana_url=GRAFANA_URL,
        prometheus_url=PROMETHEUS_URL,
        agent_manager_url=AGENT_MANAGER_URL,
        webhook_url=WEBHOOK_URL,
        vps_host=VPS_HOST,
    )

@app.route("/health")
def health():
    return jsonify({"status": "healthy", "service": "quickkitai-ops-dashboard", "version": "1.0.0"})

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    import argparse
    parser = argparse.ArgumentParser(description="QuickKitAI Ops Dashboard")
    parser.add_argument("--port", type=int, default=8086, help="Port to listen on")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="Host to bind to")
    args = parser.parse_args()

    logger.info("=" * 60)
    logger.info("QuickKitAI Ops Dashboard starting up")
    logger.info("Host: %s  Port: %d", args.host, args.port)
    logger.info("Agent Manager: %s", AGENT_MANAGER_URL)
    logger.info("Grafana: %s", GRAFANA_URL)
    logger.info("=" * 60)
    app.run(host=args.host, port=args.port, debug=False)

if __name__ == "__main__":
    main()
