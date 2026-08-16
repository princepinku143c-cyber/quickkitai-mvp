#!/usr/bin/env python3
"""Debug failing imports on VPS."""
import json
import urllib.request
import hmac
import hashlib

IP = "200.97.174.111"
SECRET = "269fa8a81890ce71333a8a1a8dde0c9989214549f87e722e35a4e81c4aee5a19"

def wh(command, timeout=30):
    url = f"http://{IP}:9001/deploy"
    payload = {"action": "exec", "command": command, "timeout": timeout}
    body = json.dumps(payload).encode()
    sig = "sha256=" + hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest()
    req = urllib.request.Request(url, data=body, headers={
        "Content-Type": "application/json", "X-Signature": sig
    })
    try:
        r = urllib.request.urlopen(req, timeout=timeout + 10)
        return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return {"success": False, "error": f"HTTP {e.code}: {e.read().decode()[:300]}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

modules = [
    "agents.learning_system",
    "agents.security", 
    "agents.self_healing",
    "agents.tool_calendar",
    "agents.tool_email",
    "agents.tool_whatsapp",
]

for mod in modules:
    print(f"\n=== {mod} ===")
    r = wh(f"cd /opt/data/quickkitai_mvp && python3 -c \"import sys; sys.path.insert(0,'.'); import {mod}\" 2>&1", timeout=15)
    print(f"  OUT: {r.get('out','')[:200]}")
    print(f"  ERR: {r.get('err','')[:1000]}")
