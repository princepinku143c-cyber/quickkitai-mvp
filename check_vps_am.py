#!/usr/bin/env python3
"""Check current agent_manager.py on VPS."""
import json, urllib.request, hmac, hashlib

IP = "200.97.174.111"
SECRET = "269fa8a81890ce71333a8a1a8dde0c9989214549f87e722e35a4e81c4aee5a19"

def wh(command, timeout=30):
    url = f"http://{IP}:9001/deploy"
    payload = {"action": "exec", "command": command, "timeout": timeout}
    body = json.dumps(payload).encode()
    sig = "sha256=" + hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json", "X-Signature": sig})
    try:
        r = urllib.request.urlopen(req, timeout=timeout + 10)
        return json.loads(r.read().decode())
    except Exception as e:
        return {"success": False, "error": str(e)}

# Check current agent_manager on VPS
r = wh("head -20 /opt/data/quickkitai_mvp/agent_manager.py && echo '---SIZE---' && wc -l /opt/data/quickkitai_mvp/agent_manager.py", timeout=10)
print("VPS agent_manager.py:")
print(r.get('out','')[:1000])
print("ERR:", r.get('err','')[:200])
