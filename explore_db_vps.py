#!/usr/bin/env python3
"""Explore n8n database schema via Grafana datasource query API"""
import urllib.request, json, http.cookiejar

VPS = "http://200.97.174.111"
cookie_jar = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cookie_jar))

# Login
login_data = json.dumps({"user": "admin", "password": "admin123"}).encode()
req = urllib.request.Request(f"{VPS}:3030/login", data=login_data,
    headers={"Content-Type": "application/json"}, method="POST")
opener.open(req, timeout=10)
print("Logged in to Grafana")

# Get datasource UID for QuickKitAI DB
req = urllib.request.Request(f"{VPS}:3030/api/datasources", method="GET")
resp = opener.open(req, timeout=10)
dss = json.loads(resp.read())
ds_uid = None
for ds in dss:
    if ds["name"] == "QuickKitAI DB":
        ds_uid = ds["uid"]
        print(f"Data source UID: {ds_uid}")
        break

def grafana_query(sql):
    """Run SQL query via Grafana datasource query API"""
    body = {
        "queries": [{
            "refId": "A",
            "datasource": {"type": "postgres", "uid": ds_uid},
            "rawSql": sql,
            "format": "table"
        }]
    }
    req = urllib.request.Request(
        f"{VPS}:3030/api/ds/query",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    try:
        resp = opener.open(req, timeout=15)
        return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        print(f"  Query error: HTTP {e.code}")
        print(f"  Response: {e.read().decode()[:200]}")
        return None

# Test connection
print("\n=== Testing DB Connection ===")
r = grafana_query("SELECT 1 as test")
if r:
    print(f"DB connection OK: {json.dumps(r, indent=2)[:300]}")

# Get tables
print("\n=== Tables in n8n database ===")
r = grafana_query("""
    SELECT table_name, table_schema, 
           (SELECT count(*) FROM information_schema.columns WHERE table_name=t.table_name) as col_count
    FROM information_schema.tables t
    WHERE table_schema NOT IN ('pg_catalog', 'information_schema')
    ORDER BY table_schema, table_name
""")
if r and "results" in r:
    frames = r["results"].get("A", {}).get("frames", [])
    for frame in frames:
        values = frame.get("data", {}).get("values", [])
        if values and len(values) >= 2:
            for i in range(len(values[0])):
                print(f"  {values[0][i]:40s} {values[1][i]:15s} cols={values[2][i]}")

# Get table details for key tables
print("\n=== Key tables schema ===")
key_tables = ["webhook_entity", "workflow", "execution_entity", "workflow_statistics", "event_destinations"]
for tbl in key_tables:
    r = grafana_query(f"""
        SELECT column_name, data_type, is_nullable, column_default
        FROM information_schema.columns
        WHERE table_name = '{tbl}' AND table_schema = 'public'
        ORDER BY ordinal_position
    """)
    if r and "results" in r:
        frames = r["results"].get("A", {}).get("frames", [])
        print(f"\n  {tbl}:")
        for frame in frames:
            values = frame.get("data", {}).get("values", [])
            if values and len(values) >= 2:
                for i in range(len(values[0])):
                    print(f"    {values[0][i]:30s} {values[1][i]:20s} nullable={values[2][i]:5s} default={values[3][i] or '-'}")
