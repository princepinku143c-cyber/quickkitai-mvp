#!/usr/bin/env python3
"""
QuickKitAI Dashboard Control - Status server + HTML UI (port 8800)
Serves: / (HTML dashboard), /api/status, /api/agents, /api/skills, /health
"""
import http.server
import json
import urllib.request
from datetime import datetime
from urllib.parse import urlparse

HOST, PORT = "0.0.0.0", 8800
WH = "http://172.17.0.1:9001/exec"


def wh(c, t=20):
    try:
        p = json.dumps({"command": c}).encode()
        r = urllib.request.Request(WH, data=p, headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(r, timeout=t) as x:
            return json.loads(x.read().decode())
    except Exception as e:
        return {"output": f"E:{e}", "exit_code": -1}


def docker_status():
    r = wh("docker ps --format '{{.Names}}={{.Status}}' | grep -E 'quickkitai_|traefik|n8n'")
    c = {}
    for l in r.get('output', '').strip().split('\n'):
        if '=' in l:
            n, s = l.split('=', 1)
            c[n] = s.split()[0][:12]
    return c


def agent_status():
    r = wh("curl -s http://127.0.0.1:8087/api/agents 2>/dev/null")
    if not r or not r.get('output', ''):
        return {"error": "Agent Manager down"}
    try:
        d = json.loads(r['output'])
        agents = d.get('agents', {})
        out = {}
        for n, i in agents.items():
            out[n] = {
                "status": i.get("status", "?")[:7],
                "health": "ok" if i.get("health_ok") else "!",
                "errors": i.get("error_count", 0),
                "desc": i.get("description", "")[:40]
            }
        return out
    except Exception:
        return {"error": "parse fail"}


def smart_skills():
    r = wh("grep -n '^class.*Skill:' /opt/data/quickkitai_mvp/agents/smart_skills.py | grep -vi 'result\\|registry\\|mixin\\|category'")
    s = [l.split('class')[1].split('(')[0].strip() for l in r.get('output', '').split('\n') if 'class' in l]
    return [x for x in s if len(x) > 3]


HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>QuickKitAI Dashboard</title>
<style>
  :root{--bg:#0d1117;--card:#161b22;--green:#3fb950;--red:#f85149;--blue:#58a6ff;--txt:#e6edf3;--mut:#8b949e}
  *{box-sizing:border-box;margin:0;padding:0}
  body{font-family:-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--txt);padding:16px;max-width:900px;margin:0 auto}
  h1{font-size:22px;margin-bottom:4px}
  .sub{color:var(--mut);font-size:13px;margin-bottom:16px}
  .grid{display:grid;gap:12px}
  .sec-title{font-size:15px;color:var(--blue);margin:20px 0 8px;font-weight:600}
  .card{background:var(--card);border:1px solid #21262d;border-radius:10px;padding:12px}
  .row{display:flex;justify-content:space-between;align-items:center;padding:6px 0;border-bottom:1px solid #21262d}
  .row:last-child{border-bottom:none}
  .name{font-size:14px}
  .desc{font-size:11px;color:var(--mut)}
  .badge{font-size:11px;padding:2px 8px;border-radius:20px;font-weight:600}
  .ok{background:rgba(63,185,80,.15);color:var(--green)}
  .bad{background:rgba(248,81,73,.15);color:var(--red)}
  .pill{display:inline-block;background:#21262d;color:var(--mut);font-size:11px;padding:2px 8px;border-radius:20px;margin:2px}
  .stat{display:flex;gap:10px}
  .stat .box{flex:1;background:var(--card);border:1px solid #21262d;border-radius:10px;padding:14px;text-align:center}
  .stat .num{font-size:26px;font-weight:700}
  .stat .lbl{font-size:11px;color:var(--mut);margin-top:4px}
  .err{color:var(--red);font-size:13px}
  #ts{font-size:11px;color:var(--mut)}
  .tabs{display:flex;gap:8px;margin:12px 0}
  .tab{background:var(--card);border:1px solid #21262d;color:var(--mut);padding:8px 14px;border-radius:8px;cursor:pointer;font-size:13px}
  .tab.active{background:var(--blue);color:#0d1117;font-weight:600}
  .panel{display:none}
  .panel.active{display:block}
  iframe.crm{width:100%;height:600px;border:1px solid #21262d;border-radius:10px;background:#fff}
  .btn{display:inline-block;background:var(--blue);color:#0d1117;padding:8px 16px;border-radius:8px;cursor:pointer;font-size:13px;font-weight:600;margin:4px}
  .btn.red{background:var(--red)}
  .ctrl-row{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0}
  .ctrl-stat{font-size:12px;color:var(--mut);margin-top:8px}
</style>
</head>
<body>
  <h1>🚀 QuickKitAI Dashboard</h1>
  <div class="sub">Swarm Coordinator · Real-time system status · <span id="ts">loading…</span></div>

  <div class="stat" id="stats"></div>

  <div class="sec-title">🐳 Docker Services</div>
  <div class="grid" id="docker"></div>

  <div class="sec-title">🤖 Agents (24)</div>
  <div class="grid" id="agents"></div>

  <div class="sec-title">🧩 Smart Skills</div>
  <div class="card" id="skills"></div>

  <div class="tabs">
    <div class="tab active" onclick="showTab('crm')">🏢 CRM (Twenty)</div>
    <div class="tab" onclick="showTab('ctrl')">🎛️ Control Panel</div>
  </div>

  <div class="panel active" id="crm">
    <iframe class="crm" src="https://crm.quickkitai.com" title="Twenty CRM"></iframe>
  </div>

  <div class="panel" id="ctrl">
    <div class="ctrl-row">
      <div class="btn" onclick="fetch('/api/ctrl?a=restart_dash').then(()=>alert('Dashboard restart signal sent'))">🔄 Restart Dashboard</div>
      <div class="btn" onclick="fetch('/api/ctrl?a=restart_am').then(()=>alert('Agent Manager restart signal sent'))">🤖 Restart Agents</div>
      <div class="btn red" onclick="fetch('/api/ctrl?a=restart_tunnel').then(()=>alert('Tunnel restart signal sent'))">🌐 Restart Tunnel</div>
    </div>
    <div class="ctrl-stat" id="ctrl-stat">Control actions trigger systemd/process restart via webhook.</div>
  </div>

<script>
function showTab(id){
  document.querySelectorAll('.tab').forEach(t=>t.classList.remove('active'));
  document.querySelectorAll('.panel').forEach(p=>p.classList.remove('active'));
  event.target.classList.add('active');
  document.getElementById(id).classList.add('active');
}
async function load(){
  try{
    const r=await fetch('/api/status');const d=await r.json();
    document.getElementById('ts').textContent=d.ts;
    // stats
    const ags=Object.keys(d.agents||{});
    const dk=Object.keys(d.docker||{});
    const sk=(d.skills||[]).length;
    document.getElementById('stats').innerHTML=
      `<div class="box"><div class="num" style="color:var(--green)">${ags.length}</div><div class="lbl">Agents</div></div>`+
      `<div class="box"><div class="num" style="color:var(--blue)">${dk.length}</div><div class="lbl">Docker</div></div>`+
      `<div class="box"><div class="num" style="color:var(--blue)">${sk}</div><div class="lbl">Skills</div></div>`;
    // docker
    let dh='';
    for(const[n,s]of Object.entries(d.docker||{})){
      const up=/up|healthy/i.test(s);
      dh+=`<div class="row"><span class="name">${n}</span><span class="badge ${up?'ok':'bad'}">${s}</span></div>`;
    }
    document.getElementById('docker').innerHTML=dh||'<div class="err">no data</div>';
    // agents
    let ah='';
    for(const[n,a]of Object.entries(d.agents||{})){
      if(n==='error'){ah+=`<div class="err">${a}</div>`;continue;}
      const h=a.health==='ok';
      ah+=`<div class="row"><div><div class="name">${n}</div><div class="desc">${a.desc||''}</div></div>`+
           `<span class="badge ${h?'ok':'bad'}">${a.status}${a.errors?(' ·'+a.errors+'e'):''}</span></div>`;
    }
    document.getElementById('agents').innerHTML=ah||'<div class="err">no data</div>';
    // skills
    document.getElementById('skills').innerHTML=(d.skills||[]).map(s=>`<span class="pill">${s}</span>`).join('')||'<div class="err">no data</div>';
  }catch(e){
    document.getElementById('ts').textContent='ERROR: '+e.message;
  }
}
load();setInterval(load,15000);
</script>
</body>
</html>"""


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def _send(self, obj, is_html=False):
        self.send_response(200)
        self.send_header('Content-Type', 'text/html' if is_html else 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Connection', 'close')
        self.end_headers()
        body = HTML.encode() if is_html else json.dumps(obj, indent=2).encode()
        self.wfile.write(body)
        self.wfile.flush()

    def do_GET(self):
        p = urlparse(self.path).path
        try:
            if p in ('/', '/index.html'):
                self._send(None, is_html=True)
            elif p == '/api/status':
                o = {"service": "QuickKitAI", "ts": datetime.now().isoformat(),
                     "docker": docker_status(), "agents": agent_status(), "skills": smart_skills()}
                self._send(o)
            elif p == '/health':
                self._send({"ok": True})
            elif p == '/api/agents':
                self._send(agent_status())
            elif p == '/api/skills':
                self._send(smart_skills())
            elif p == '/api/ctrl':
                a = urlparse(self.path).query
                act = dict(q.split('=') for q in a.split('&') if '=' in q).get('a', '')
                res = wh(f"echo CTRL_ACTION:{act}")
                self._send({"action": act, "result": res.get('output', '')[:200]})
            else:
                self._send({"endpoints": ["/", "/api/status", "/api/agents", "/api/skills", "/health"]})
        except Exception as e:
            try:
                self._send({"error": str(e)[:100]})
            except Exception:
                pass

    def log_message(self, *a):
        pass


def main():
    httpd = http.server.ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"DASHBOARD:{PORT}")
    httpd.serve_forever()


if __name__ == "__main__":
    main()
