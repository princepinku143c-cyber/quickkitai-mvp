#!/usr/bin/env python3
"""
Set QuickKitAI security headers via Cloudflare Transform Rules (Response Headers)
Proper API format verified working 2026-07-31.
Phase: http_response_headers_transform
Headers: OBJECT format {name: {operation, value}}
"""
import os, json, sys, urllib.request, urllib.error

CF_TOKEN = os.environ.get("CF_API_TOKEN")
ZONE_ID = os.environ.get("ZONE_ID")

if not CF_TOKEN or not ZONE_ID:
    try:
        d = json.load(open('/opt/data/quickkitai_mvp/vault/credentials.json'))
        CF_TOKEN = d['cloudflare']['api_token']
        ZONE_ID = d['cloudflare']['zone_id']
    except Exception as e:
        print(f"Cannot load CF token: {e}")
        sys.exit(1)

URL = f"https://api.cloudflare.com/client/v4/zones/{ZONE_ID}/rulesets"
headers = {"Authorization": f"Bearer {CF_TOKEN}", "Content-Type": "application/json"}

headers_obj = {
    "X-Content-Type-Options": {"operation": "set", "value": "nosniff"},
    "X-Frame-Options": {"operation": "set", "value": "DENY"},
    "X-XSS-Protection": {"operation": "set", "value": "1; mode=block"},
    "Referrer-Policy": {"operation": "set", "value": "strict-origin-when-cross-origin"},
    "Content-Security-Policy": {"operation": "set", "value": "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https://*.quickkitai.com; connect-src 'self' https://*.quickkitai.com https://api.crm.quickkitai.com wss://*.quickkitai.com; frame-ancestors 'none'; form-action 'self'; base-uri 'self'; object-src 'none'"},
    "Strict-Transport-Security": {"operation": "set", "value": "max-age=31536000; includeSubDomains; preload"}
}

# Check if ruleset already exists
try:
    req = urllib.request.Request(f"{URL}?phase=http_response_headers_transform", headers=headers)
    r = urllib.request.urlopen(req)
    existing = json.loads(r.read()).get("result", [])
    ruleset_id = None
    for rs in existing:
        if rs.get("description") == "Add security headers to all responses":
            ruleset_id = rs["id"]
            break
except Exception:
    ruleset_id = None

payload = {
    "name": "QuickKitAI Security Headers",
    "kind": "zone",
    "phase": "http_response_headers_transform",
    "description": "Add security headers to all responses",
    "rules": [{"action": "rewrite", "expression": "true", "description": "sec", "action_parameters": {"headers": headers_obj}}]
}

if ruleset_id:
    method, url = "PUT", f"{URL}/{ruleset_id}"
else:
    method, url = "POST", URL

req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=headers, method=method)
try:
    r = urllib.request.urlopen(req)
    out = json.loads(r.read())
    if out.get("success"):
        print("✅ Security headers rule deployed")
        print(f"   Ruleset ID: {out.get('result',{}).get('id','')}")
    else:
        print("❌ Failed:", out.get("errors"))
except urllib.error.HTTPError as e:
    print(f"❌ API error {e.code}: {e.read().decode()[:300]}")
