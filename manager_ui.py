#!/usr/bin/env python3
"""
QuickKitAI Manager UI (port 8801) — Business Analytics + Agent Dashboard
Professional admin panel with leads, revenue, agent performance charts.
"""
import json, sys, os
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.request import Request, urlopen
from urllib.parse import urlparse

PORT = 8801
BASE = "https://crm.quickkitai.com"
EMAIL = "alonebubby@gmail.com"
PASSWORD = "963963963"
WEBHOOK = "http://172.17.0.1:9001/exec"

HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>QuickKitAI Manager</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4"></script>
<style>
*{margin:0;padding:0;box-sizing:border-box;font-family:system-ui,-apple-system,sans-serif}
body{background:#0f172a;color:#e2e8f0;min-height:100vh}
.nav{background:#1e293b;padding:16px 24px;display:flex;align-items:center;gap:16px;border-bottom:1px solid #334155}
.nav h1{font-size:20px;font-weight:700;background:linear-gradient(135deg,#60a5fa,#a78bfa);-webkit-background-clip:text;-webkit-text-fill-color:transparent}
.nav span{color:#94a3b8;font-size:14px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px;padding:24px;max-width:1400px;margin:0 auto}
.card{background:#1e293b;border-radius:12px;padding:20px;border:1px solid #334155}
.card h3{font-size:14px;color:#94a3b8;margin-bottom:8px;text-transform:uppercase;letter-spacing:1px}
.card .value{font-size:32px;font-weight:700;color:#f8fafc}
.card .small{font-size:12px;color:#64748b;margin-top:4px}
.card .chart-container{height:200px;margin-top:12px}
.wide{grid-column:1/-1}
table{width:100%;border-collapse:collapse;font-size:14px}
th{text-align:left;padding:10px 8px;color:#94a3b8;font-weight:600;border-bottom:2px solid #334155}
td{padding:10px 8px;border-bottom:1px solid #1e293b;color:#cbd5e1}
tr:hover{background:#334155}
.badge{background:#10b98120;color:#10b981;padding:2px 8px;border-radius:4px;font-size:12px}
.badge.warning{background:#f59e0b20;color:#f59e0b}
.badge.danger{background:#ef444420;color:#ef4444}
@media(max-width:768px){.grid{padding:12px;gap:12px}.card .value{font-size:24px}}
</style>
</head>
<body>
<div class="nav"><h1>QuickKitAI</h1><span>Manager</span></div>
<div class="grid" id="root">Loading...</div>
<script>
async function load(){let r=await fetch('/api/data'),d=await r.json();render(d)}
function render(d){let h='';
h+='<div class="card"><h3>Total Companies</h3><div class="value">'+(d.companies||0)+'</div><div class="small">In CRM</div></div>';
h+='<div class="card"><h3>Total People</h3><div class="value">'+(d.people||0)+'</div><div class="small">Contacts</div></div>';
h+='<div class="card"><h3>Active Agents</h3><div class="value">'+(d.agents||'-')+'</div><div class="small">Running</div></div>';
h+='<div class="card"><h3>System Status</h3><div class="value" style="color:'+(d.system==='OK'?'#10b981':'#ef4444')+'">'+d.system+'</div><div class="small">All services</div></div>';
h+='<div class="card wide"><h3>Companies</h3><table><tr><th>Name</th><th>Domain</th><th>Status</th></tr>';
if(d.companies_list) for(let c of d.companies_list){h+='<tr><td>'+c.name+'</td><td>'+(c.domain||'-')+'</td><td><span class="badge">Active</span></td></tr>';}
h+='</table></div>';
document.getElementById('root').innerHTML=h;}
load();
</script>
</body>
</html>"""

def gql(query, token=None):
    h = {"Content-Type": "application/json"}
    if token: h["Authorization"] = f"Bearer {token}"
    data = json.dumps({"query": query}).encode()
    try:
        resp = urlopen(Request(f"{BASE}/graphql", data=data, headers=h), timeout=15)
        return json.loads(resp.read())
    except Exception as e:
        return {"error": str(e)}

def get_token():
    for m in ["generateToken", "loginByEmail", "signIn"]:
        q = 'mutation{%s(email:"%s",password:"%s"){token}}' % (m, EMAIL, PASSWORD)
        r = gql(q)
        if "errors" not in r:
            tok = r.get("data", {}).get(m, {}).get("token")
            if tok: return tok
    return None

def exec_cmd(cmd):
    payload = json.dumps({"command": cmd}).encode()
    req = Request(WEBHOOK, data=payload, headers={"Content-Type": "application/json"})
    try:
        resp = json.loads(urlopen(req, timeout=15).read())
        return resp.get("output", "")
    except: return ""

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api/data":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            data = {}
            tok = get_token()
            if tok:
                r = gql("{companies{edges{node{id name domainName}}}}", tok)
                if "data" in r:
                    edges = r["data"].get("companies", {}).get("edges", [])
                    data["companies"] = len(edges)
                    data["companies_list"] = [e["node"] for e in edges[:10]]
                r2 = gql("{people{edges{node{id name email}}}}", tok)
                if "data" in r2:
                    data["people"] = len(r2["data"].get("people", {}).get("edges", []))
            pm2 = exec_cmd("pm2 list")
            online = pm2.count("online")
            data["agents"] = str(online)
            data["system"] = "OK" if data.get("companies", 0) > 0 else "CHECK"
            self.wfile.write(json.dumps(data).encode())
        else:
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(HTML.encode())

if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", PORT), Handler)
    print(f"Manager UI on :{PORT}")
    server.serve_forever()
