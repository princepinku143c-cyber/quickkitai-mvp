#!/usr/bin/env python3
"""Fix Grafana datasource - proper update approach"""
import urllib.request, json, http.cookiejar

VPS = "http://200.97.174.111"
cookie_jar = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cookie_jar))

# Login
login_data = json.dumps({"user": "admin", "password": "admin123"}).encode()
req = urllib.request.Request(f"{VPS}:3030/login", data=login_data,
    headers={"Content-Type": "application/json"}, method="POST")
opener.open(req, timeout=10)

# Get the datasource info
req = urllib.request.Request(f"{VPS}:3030/api/datasources/name/QuickKitAI%20DB", method="GET")
resp = opener.open(req, timeout=10)
ds = json.loads(resp.read())
ds_id = ds["id"]
print(f"Datasource ID: {ds_id}, Current URL: {ds['url']}")

# Try proper update payload - just the fields Grafana expects
update_body = {
    "name": "QuickKitAI DB",
    "type": "postgres",
    "url": "172.17.0.1:5432",
    "user": "n8n",
    "database": "n8n",
    "access": "proxy",
    "basicAuth": False,
    "isDefault": False,
    "jsonData": {
        "sslmode": "disable",
        "postgresVersion": 1600
    },
    "secureJsonData": {
        "password": "quickkitai_secure_2026"
    }
}

print(f"\nUpdating datasource...")
req = urllib.request.Request(
    f"{VPS}:3030/api/datasources/{ds_id}",
    data=json.dumps(update_body).encode(),
    headers={"Content-Type": "application/json"},
    method="PUT"
)
try:
    resp = opener.open(req, timeout=10)
    result = json.loads(resp.read())
    print(f"Update result: {json.dumps(result, indent=2)[:300]}")
except urllib.error.HTTPError as e:
    body = e.read().decode()
    print(f"Update error: HTTP {e.code}")
    print(f"  Response: {body[:500]}")

# Verify the update
req = urllib.request.Request(f"{VPS}:3030/api/datasources/name/QuickKitAI%20DB", method="GET")
resp = opener.open(req, timeout=10)
ds = json.loads(resp.read())
print(f"\nVerification - URL is now: {ds['url']}")

# Try a query
print(f"\n=== Testing query ===")
query_body = {
    "queries": [{
        "refId": "A",
        "datasource": {"type": "postgres", "uid": ds["uid"]},
        "rawSql": "SELECT 1 as test, current_timestamp as ts",
        "format": "table"
    }]
}
req = urllib.request.Request(
    f"{VPS}:3030/api/ds/query",
    data=json.dumps(query_body).encode(),
    headers={"Content-Type": "application/json"},
    method="POST"
)
try:
    resp = opener.open(req, timeout=10)
    result = json.loads(resp.read())
    print(f"Query result: {json.dumps(result, indent=2)[:500]}")
except urllib.error.HTTPError as e:
    body = json.loads(e.read().decode())
    print(f"Query error: HTTP {e.code}")
    # Try to get more detail
    err_detail = body.get("results", {}).get("A", {}).get("error", "no detail")
    print(f"  Error: {err_detail}")
