import json, base64, urllib.request

N8N = "http://localhost:5678"
USER, PASS = "admin", "quickkitai_admin_2026"
auth = base64.b64encode(f"{USER}:{PASS}".encode()).decode()

# Load workflow JSON
wf = json.load(open("/opt/data/quickkitai_mvp/n8n_workflows/lead_sync.json"))

def api(path, method="GET", data=None):
    req = urllib.request.Request(
        N8N + path,
        data=json.dumps(data).encode() if data else None,
        headers={"Authorization": f"Basic {auth}", "Content-Type": "application/json"},
        method=method,
    )
    try:
        return json.load(urllib.request.urlopen(req, timeout=20))
    except urllib.error.HTTPError as e:
        return {"_err": e.read().decode()[:300], "_code": e.code}

# Import
r = api("/api/v1/workflows", "POST", wf)
if "id" in r:
    wid = r["id"]
    print("IMPORTED id:", wid)
    # Activate
    a = api(f"/api/v1/workflows/{wid}/activate", "POST")
    print("ACTIVATE:", "OK" if a.get("active") else a.get("_err", "?"))
else:
    print("IMPORT_FAIL:", r.get("_err", r)[:200])
