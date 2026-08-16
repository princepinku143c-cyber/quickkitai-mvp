import json, urllib.request

KUMA = "http://localhost:3001"

def call(path, data=None, hdr=None):
    req = urllib.request.Request(
        KUMA + path,
        data=json.dumps(data).encode() if data else None,
        headers={**{"Content-Type": "application/json"}, **(hdr or {})},
        method="POST" if data else "GET",
    )
    return json.load(urllib.request.urlopen(req, timeout=15))

# 1. Setup (first time)
try:
    st = call("/api/setup/status")
    if st.get("status") != 1:
        call("/api/setup", {"username": "admin", "password": "QuickKitAI2026!", "title": "QuickKitAI"})
        print("SETUP_DONE")
    else:
        print("ALREADY_SETUP")
except Exception as e:
    print("SETUP_ERR:", e)

# 2. Login
r = call("/api/auth/login", {"username": "admin", "password": "QuickKitAI2026!"})
JWT = r.get("jwt")
print("JWT:", "YES" if JWT else "NO")
if not JWT:
    print("ERR", r)
    raise SystemExit(1)

H = {"Authorization": f"Bearer {JWT}"}

# 3. Notification (webhook -> our exec)
notif_body = {
    "name": "QuickKitAI Alert",
    "active": True,
    "isDefault": True,
    "type": "webhook",
    "config": {
        "url": "http://172.17.0.1:9001/exec",
        "contentType": "application/json",
        "body": '{"command":"echo KUMA_ALERT: {{msg}}"}',
    },
}
n = call("/api/add-notification", notif_body, H)
NID = n.get("notification_id")
print("NOTIF_ID:", NID or n.get("msg", "ERR"))
if not NID:
    # already exists? fetch list
    lst = call("/api/notification-list", None, H)
    for x in lst.get("data", []):
        if x.get("name") == "QuickKitAI Alert":
            NID = x.get("id")
            break

# 4. Monitors
svcs = [
    ("Dashboard", "https://dash.quickkitai.com"),
    ("CRM", "https://crm.quickkitai.com/healthz"),
    ("n8n", "http://localhost:5678/healthz"),
    ("Kuma", "http://localhost:3001"),
    ("AgentMgr", "http://localhost:8087/health"),
]
for nm, url in svcs:
    m = call("/api/add-monitor", {
        "name": nm,
        "type": "http",
        "url": url,
        "interval": 60,
        "notificationIDList": [NID] if NID else [],
    }, H)
    print(f"  {nm}: {'OK' if m.get('ok') else m.get('msg', '?')}")
print("ALL_DONE")
