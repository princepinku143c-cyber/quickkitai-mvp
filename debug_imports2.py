#!/usr/bin/env python3
"""Debug failing imports on VPS - capture stderr separately."""
import json
import urllib.request
import hmac
import hashlib
import base64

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
        return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, {"success": False, "error": e.read().decode()[:500]}
    except Exception as e:
        return 0, {"success": False, "error": str(e)}

# Test with redirecting stderr to stdout
codes = [
    "learning_system",
    "security",
    "self_healing",
    "tool_calendar",
    "tool_email",
    "tool_whatsapp"
]

for mod in codes:
    print(f"\n=== agents.{mod} ===")
    # Use Python to capture stderr properly
    code = f"""
import sys, traceback
sys.path.insert(0, '/opt/data/quickkitai_mvp')
try:
    import agents.{mod}
    print('OK: import succeeded')
    print('ATTRS:', [x for x in dir(agents.{mod}) if not x.startswith('_')])
except Exception:
    traceback.print_exc()
    print('FAILED')
"""
    encoded = base64.b64encode(code.encode()).decode()
    cmd = f"python3 -c \"$(echo '{encoded}' | base64 -d)\" 2>&1"
    status, r = wh(cmd, timeout=15)
    print(f"  HTTP {status}")
    print(f"  OUT: {r.get('out','')[:500]}")
    print(f"  ERR: {r.get('err','')[:300]}")
