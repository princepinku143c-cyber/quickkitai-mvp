#!/usr/bin/env python3
"""
QuickKitAI Control Dashboard
Lightweight on/off toggles for CRM, Agents, Automation, Dashboard
Calls webhook exec to execute COMMANDS on host
"""
from http.server import HTTPServer, BaseHTTPRequestHandler
import json, urllib.request, urllib.error, ssl, socket
from pathlib import Path

class ReuseAddrHTTPServer(HTTPServer):
    def server_bind(self):
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        super().server_bind()

WEBHOOK = "http://172.17.0.1:9001/exec"
COMMANDS = {
  "crm": {
    "on": "docker compose up -d twenty twenty-db",
    "off": "docker compose stop twenty twenty-db",
  },
  "agents": {
    "on": "docker compose up -d n8n redis qdrant",
    "off": "docker compose stop n8n redis qdrant",
  },
  "automation": {
    "on": "curl -s -X POST http://172.17.0.1:9001/exec -H 'Content-Type: application/json' -d '{\"command\": \"curl -s -X POST http://localhost:5673/rest/workflows/xgXWdImFE9Pl3oLd/resume -H \\\"Content-Type: application/json\\\" \"}'",
    "off": "curl -s -X POST http://172.17.0.1:9001/exec -H 'Content-Type: application/json' -d '{\"command\": \"curl -s -X POST http://localhost:5673/rest/workflows/xgXWdImFE9Pl3oLd/pause -H \\\"Content-Type: application/json\\\" \"}'",
  },
  "dashboard": {
    "on": "crontab -l 2>/dev/null | grep -v SUSPEND_DASH || echo active",
    "off": "echo Dashboard updates suspended",
  },
}
STATE = {"crm": True, "agents": True, "automation": True, "dashboard": True}
HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>QuickKitAI Control Center</title>
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body {
    font-family: 'Segoe UI', system-ui, sans-serif;
    background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
    color: #e2e8f0;
    min-height: 100vh;
    padding: 20px;
  }
  .header {
    text-align: center;
    padding: 20px;
    margin-bottom: 30px;
  }
  .header h1 {
    font-size: 2rem;
    background: linear-gradient(90deg, #3b82f6, #06b6d4);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 8px;
  }
  .header p { color: #94a3b8; font-size: 0.95rem; }
  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
    gap: 20px;
    max-width: 1200px;
    margin: 0 auto;
  }
  .card {
    background: rgba(255,255,255,0.03);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 16px;
    padding: 24px;
    backdrop-filter: blur(10px);
    transition: all 0.3s;
  }
  .card:hover {
    border-color: rgba(59,130,246,0.3);
    transform: translateY(-2px);
  }
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 16px;
  }
  .card-title {
    font-size: 1.1rem;
    font-weight: 600;
    color: #f1f5f9;
  }
  .status-dot {
    width: 10px; height: 10px;
    border-radius: 50%;
    background: #ef4444;
    box-shadow: 0 0 8px #ef4444;
    transition: all 0.4s;
  }
  .status-dot.on {
    background: #22c55e;
    box-shadow: 0 0 8px #22c55e;
  }
  .card-desc {
    color: #94a3b8;
    font-size: 0.85rem;
    margin-bottom: 20px;
    line-height: 1.5;
  }
  .toggle-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
  }
  .toggle-label {
    font-size: 0.9rem;
    color: #cbd5e1;
    font-weight: 500;
  }
  .toggle {
    position: relative;
    width: 56px; height: 28px;
    background: #334155;
    border-radius: 28px;
    cursor: pointer;
    transition: background 0.3s;
    border: none;
    padding: 0;
  }
  .toggle.on { background: #3b82f6; }
  .toggle::after {
    content: '';
    position: absolute;
    top: 3px; left: 3px;
    width: 22px; height: 22px;
    background: white;
    border-radius: 50%;
    transition: transform 0.3s;
    box-shadow: 0 2px 4px rgba(0,0,0,0.3);
  }
  .toggle.on::after { transform: translateX(28px); }
  .last-action {
    margin-top: 16px;
    padding: 10px 14px;
    background: rgba(59,130,246,0.08);
    border-left: 3px solid #3b82f6;
    border-radius: 6px;
    font-size: 0.8rem;
    color: #94a3b8;
    font-family: 'Courier New', monospace;
    min-height: 40px;
  }
  .system-info {
    max-width: 1200px;
    margin: 30px auto 0;
    background: rgba(255,255,255,0.03);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 12px;
    padding: 16px 24px;
    display: flex;
    justify-content: space-around;
    flex-wrap: wrap;
    gap: 20px;
  }
  .info-item { text-align: center; }
  .info-value {
    font-size: 1.4rem;
    font-weight: 700;
    color: #3b82f6;
  }
  .info-label {
    font-size: 0.75rem;
    color: #64748b;
    text-transform: uppercase;
    letter-spacing: 0.05em;
  }
  .notification {
    position: fixed;
    top: 20px; right: 20px;
    padding: 12px 20px;
    background: #22c55e;
    color: white;
    border-radius: 8px;
    font-weight: 500;
    opacity: 0;
    transform: translateX(100px);
    transition: all 0.4s;
    z-index: 100;
    max-width: 350px;
  }
  .notification.show {
    opacity: 1;
    transform: translateX(0);
  }
  .notification.error {
    background: #ef4444;
  }
</style>
</head>
<body>
  <div class="header">
    <h1>⚡ QuickKitAI Control Center</h1>
    <p>Real Estate AI Agency — One-Click Control Panel</p>
  </div>

  <div class="grid">
    <!-- CRM -->
    <div class="card">
      <div class="card-header">
        <div class="card-title">📋 CRM (Twenty)</div>
        <div class="status-dot" id="status-crm"></div>
      </div>
      <div class="card-desc">Customer database, leads, properties, deals</div>
      <div class="toggle-row">
        <span class="toggle-label">Active</span>
        <button class="toggle on" onclick="toggle('crm')" id="btn-crm"></button>
      </div>
      <div class="last-action" id="last-crm">Ready</div>
    </div>

    <!-- AI Agents -->
    <div class="card">
      <div class="card-header">
        <div class="card-title">🤖 AI Agents</div>
        <div class="status-dot" id="status-agents"></div>
      </div>
      <div class="card-desc">Sales, support, analytics, voice agents</div>
      <div class="toggle-row">
        <span class="toggle-label">Active</span>
        <button class="toggle on" onclick="toggle('agents')" id="btn-agents"></button>
      </div>
      <div class="last-action" id="last-agents">Ready</div>
    </div>

    <!-- Automation -->
    <div class="card">
      <div class="card-header">
        <div class="card-title">⚙️ Automation (n8n)</div>
        <div class="status-dot" id="status-automation"></div>
      </div>
      <div class="card-desc">Webhooks, workflows, lead capture, emails</div>
      <div class="toggle-row">
        <span class="toggle-label">Active</span>
        <button class="toggle on" onclick="toggle('automation')" id="btn-automation"></button>
      </div>
      <div class="last-action" id="last-automation">Ready</div>
    </div>

    <!-- Dashboard -->
    <div class="card">
      <div class="card-header">
        <div class="card-title">📊 Dashboard Updates</div>
        <div class="status-dot" id="status-dashboard"></div>
      </div>
      <div class="card-desc">Grafana metrics, Telegram alerts, rank tracking</div>
      <div class="toggle-row">
        <span class="toggle-label">Active</span>
        <button class="toggle on" onclick="toggle('dashboard')" id="btn-dashboard"></button>
      </div>
      <div class="last-action" id="last-dashboard">Ready</div>
    </div>
  </div>

  <div class="system-info">
    <div class="info-item">
      <div class="info-value" id="sys-leads">0</div>
      <div class="info-label">Today Leads</div>
    </div>
    <div class="info-item">
      <div class="info-value" id="sys-deals">0</div>
      <div class="info-label">Active Deals</div>
    </div>
    <div class="info-item">
      <div class="info-value" id="sys-agents">8</div>
      <div class="info-label">Agents Online</div>
    </div>
    <div class="info-item">
      <div class="info-value" id="sys-revenue">₹0</div>
      <div class="info-label">Pipeline Value</div>
    </div>
  </div>

  <div class="notification" id="notification"></div>

  <script>
    const COMMANDS = {
      crm: {
        on: "docker compose up -d twenty twenty-db",
        off: "docker compose stop twenty twenty-db",
      },
      agents: {
        on: "docker compose up -d n8n redis qdrant",
        off: "docker compose stop n8n redis qdrant",
      },
      automation: {
        on: "curl -s -X POST http://172.17.0.1:9001/exec -H 'Content-Type: application/json' -d '{\\"command\\": \\"curl -s -X POST http://localhost:5673/rest/workflows/xgXWdImFE9Pl3oLd/resume -H \\\\"Content-Type: application/json\\\" \\"}'",
        off: "curl -s -X POST http://172.17.0.1:9001/exec -H 'Content-Type: application/json' -d '{\\"command\\": \\"curl -s -X POST http://localhost:5673/rest/workflows/xgXWdImFE9Pl3oLd/pause -H \\\\"Content-Type: application/json\\\" \\"}'",
      },
      dashboard: {
        on: "crontab -l 2>/dev/null | grep -v SUSPEND_DASH || echo active",
        off: "echo Dashboard updates suspended",
      },
    };

    let STATE = { crm: true, agents: true, automation: true, dashboard: true };

    function showNotification(msg, isError) {
      const el = document.getElementById('notification');
      el.textContent = msg;
      el.className = 'notification show' + (isError ? ' error' : '');
      setTimeout(() => el.className = 'notification', 3000);
    }

    async function toggle(key) {
      const cur = STATE[key];
      const next = !cur;
      STATE[key] = next;
      const btn = document.getElementById('btn-' + key);
      const status = document.getElementById('status-' + key);
      const last = document.getElementById('last-' + key);

      btn.className = 'toggle' + (next ? ' on' : '');
      status.className = 'status-dot' + (next ? ' on' : '');
      last.textContent = next ? 'Activating...' : 'Stopping...';

      try {
        const res = await fetch('/api/control', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ key, action: next ? 'on' : 'off' }),
        });
        const data = await res.json();
        last.textContent = data.output || data.message || 'Done';
        showNotification(`${key.toUpperCase()} ${next ? 'ON' : 'OFF'}`);
      } catch (e) {
        last.textContent = 'Error: ' + e.message;
        showNotification('Failed: ' + e.message, true);
      }
    }

    setInterval(async () => {
      try {
        const res = await fetch('/api/status');
        const data = await res.json();
        document.getElementById('sys-leads').textContent = data.leads || 0;
        document.getElementById('sys-deals').textContent = data.deals || 0;
        document.getElementById('sys-agents').textContent = data.agents || 0;
        document.getElementById('sys-revenue').textContent = data.revenue || '₹0';
      } catch (e) { /* ignore */ }
    }, 5000);
  </script>
</body>
</html>"""

class ControlHandler(BaseHTTPRequestHandler):
    def log_message(self, *args): pass

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(HTML.encode())
        elif self.path == "/api/status":
            self.send_json({
                "crm": STATE.get("crm", True),
                "agents": STATE.get("agents", True),
                "automation": STATE.get("automation", True),
                "dashboard": STATE.get("dashboard", True),
                "leads": 0, "deals": 0, "agents_count": 8,
                "revenue": "₹0"
            })
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        if self.path != "/api/control":
            self.send_response(404)
            self.end_headers()
            return
        length = int(self.headers.get("Content-Length", 0))
        payload = json.loads(self.rfile.read(length))
        key = payload.get("key", "")
        action = payload.get("action", "on")
        cmd = COMMANDS.get(key, {}).get(action, "")
        output = ""
        if cmd:
            try:
                req = urllib.request.Request(
                    WEBHOOK,
                    data=json.dumps({"command": cmd}).encode(),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                ctx = ssl.create_default_context()
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE
                with urllib.request.urlopen(req, timeout=20, context=ctx) as r:
                    output = r.read().decode("utf-8", errors="ignore")[:500]
            except Exception as e:
                output = f"Error: {e}"
        else:
            output = f"No command for {key}:{action}"
        self.send_json({"ok": True, "output": output})

    def send_json(self, obj):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(obj).encode())

if __name__ == "__main__":
    STATE = {"crm": True, "agents": True, "automation": True, "dashboard": True}
    ReuseAddrHTTPServer(("0.0.0.0", 8809), ControlHandler).serve_forever()
