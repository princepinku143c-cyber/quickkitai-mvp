#!/usr/bin/env python3
"""Inspect Grafana and Ops Dashboard on VPS"""
import urllib.request, json, http.cookiejar

VPS = "http://200.97.174.111"

# ---- Check Grafana ----
cookie_jar = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cookie_jar))

# Login
login_data = json.dumps({"user": "admin", "password": "admin123"}).encode()
req = urllib.request.Request(f"{VPS}:3030/login", data=login_data,
    headers={"Content-Type": "application/json"}, method="POST")
resp = opener.open(req, timeout=10)
print(f"Grafana login: HTTP {resp.status}")

# Check data sources
req = urllib.request.Request(f"{VPS}:3030/api/datasources", method="GET")
resp = opener.open(req, timeout=10)
ds = json.loads(resp.read())
print(f"\nGrafana data sources ({len(ds)}):")
for d in ds:
    print(f"  - {d['name']} (type={d['type']}, url={d.get('url','?')}, database={d.get('database','?')})")

# Check dashboards
req = urllib.request.Request(f"{VPS}:3030/api/search", method="GET")
resp = opener.open(req, timeout=10)
dashboards = json.loads(resp.read())
print(f"\nGrafana dashboards ({len(dashboards)}):")
for d in dashboards:
    print(f"  - {d['title']} (uid={d.get('uid','?')}, type={d.get('type','?')})")

# Get first dashboard JSON
if dashboards:
    uid = dashboards[0].get("uid")
    req = urllib.request.Request(f"{VPS}:3030/api/dashboards/uid/{uid}", method="GET")
    resp = opener.open(req, timeout=10)
    db_json = json.loads(resp.read())
    db = db_json["dashboard"]
    print(f"\nDashboard '{db['title']}':")
    print(f"  UID: {db.get('uid')}")
    print(f"  Panels: {len(db.get('panels', []))}")
    for p in db.get("panels", []):
        targets = p.get("targets", [])
        ds_type = p.get("type", "?")
        print(f"  - [{ds_type}] {p['title']}: targets={len(targets)}")
        for t in targets:
            print(f"      queryType={t.get('queryType','?')}, datasource={t.get('datasource',{}).get('type','?')}")

# Check org
req = urllib.request.Request(f"{VPS}:3030/api/org", method="GET")
resp = opener.open(req, timeout=10)
org = json.loads(resp.read())
print(f"\nGrafana org: {org.get('name')} (id={org.get('id')})")

# ---- Check Ops Dashboard ----
req = urllib.request.Request(f"{VPS}:8086/")
resp = urllib.request.urlopen(req, timeout=10)
html = resp.read().decode()
print(f"\nOps Dashboard: HTTP {resp.status}, {len(html)} bytes")
# Check for links
for line in html.split("\n"):
    if "grafana" in line.lower() or "3030" in line or "link" in line.lower():
        print(f"  LINK: {line.strip()[:150]}")
