import urllib.request, json, os

d = json.loads(urllib.request.urlopen("http://127.0.0.1:8083/api/health").read())
agents = d.get("agents", [])
rows = "".join(f"<tr><td>{a.get('name','?')}</td><td>{'OK' if a.get('ok') else 'FAIL'}</td><td>{a.get('error','')}</td></tr>" for a in agents)
html = f"""<!DOCTYPE html><html><head><meta charset=utf-8><title>QuickKitAI Health</title>
<style>body{{font-family:Arial;background:#0b0f1c;color:#fff;padding:20px}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #333;padding:8px}}</style></head>
<body><h1>QuickKitAI Health Dashboard</h1>
<p>Agents: {len(agents)}</p>
<table><tr><th>Agent</th><th>Status</th><th>Error</th></tr>{rows}</table></body></html>"""
open("/opt/data/quickkitai_mvp/static_live.html","w").write(html)
print("WRITTEN", len(html))
