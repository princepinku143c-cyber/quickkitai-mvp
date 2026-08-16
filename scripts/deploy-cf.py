#!/usr/bin/env python3
"""Deploy website to Cloudflare Pages - run on VPS"""
import os, hashlib, json, requests, sys

CF_TOKEN = os.environ.get("CF_API_TOKEN", "CF_TOKEN_NOT_SET") or json.loads(open("/opt/data/quickkitai_mvp/vault/credentials.json").read()).get("cloudflare", {}).get("api_token", "")
CF_ACCT = "089f6b2048cf42aaa4da9119602290bf"
DIST = "/tmp/website/dist"

H = {"Authorization": f"Bearer {CF_TOKEN}", "Content-Type": "application/json"}

# Walk dist
manifest = {}
if not os.path.isdir(DIST):
    print(f"ERROR: {DIST} not found")
    sys.exit(1)

for root, dirs, files in os.walk(DIST):
    for f in files:
        p = os.path.join(root, f)
        r = os.path.relpath(p, DIST)
        with open(p, "rb") as fh:
            manifest[r] = hashlib.sha256(fh.read()).hexdigest()

print(f"Files in manifest: {len(manifest)}")

# Ensure project exists
base = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCT}/pages/projects"
r = requests.get(f"{base}/quickkitai", headers=H)
if not r.json().get("success"):
    print("Creating Pages project...")
    r2 = requests.post(base, headers=H, json={"name":"quickkitai","production_branch":"main"})
    print(f"Create: {r2.json().get('success')}")

# Deploy
deploy_url = f"{base}/quickkitai/deployments"
r3 = requests.post(deploy_url, headers=H, json={"branch":"main","manifest":manifest})
res = r3.json()
print(f"Deploy success: {res.get('success')}")
if res.get("success"):
    d = res["result"]
    print(f"ID: {d['id']}")
    print(f"URL: {d.get('url','?')}")
    print(f"Subdomain: {d.get('subdomain','?')}")
    print(f"Quick deploy: {d.get('quick_deploy','?')}")
else:
    print(f"Error: {json.dumps(res.get('errors',[]), indent=2)}")
    print(f"Full: {json.dumps(res, indent=2)[:500]}")
