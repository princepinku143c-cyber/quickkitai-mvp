#!/usr/bin/env python3
"""Direct test of VPS webhook."""
import json
import urllib.request
import hmac
import hashlib

IP = "200.97.174.111"
SECRET = "269fa8a81890ce71333a8a1a8dde0c9989214549f87e722e35a4e81c4aee5a19"

def webhook_exec(command, timeout=30):
    url = f"http://{IP}:9001/deploy"
    payload = {"action": "exec", "command": command, "timeout": timeout}
    body = json.dumps(payload).encode()
    sig = "sha256=" + hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest()
    req = urllib.request.Request(url, data=body, headers={
        "Content-Type": "application/json",
        "X-Signature": sig
    })
    try:
        r = urllib.request.urlopen(req, timeout=timeout + 10)
        print(f"HTTP {r.status}")
        result = json.loads(r.read().decode())
        print(f"SUCCESS: {result.get('success')}")
        print(f"OUT: {result.get('out', '')[:2000]}")
        print(f"ERR: {result.get('err', '')[:500]}")
        print(f"CODE: {result.get('code')}")
        return result
    except urllib.error.HTTPError as e:
        print(f"HTTP ERROR {e.code}: {e.read().decode()[:500]}")
        return None
    except Exception as e:
        print(f"ERROR: {e}")
        return None

# Simple test
print("=== HOSTNAME ===")
webhook_exec("hostname", timeout=10)

print("\n=== CHECK DIRECTORIES ===")
webhook_exec("ls -la /opt/data/quickkitai_mvp/ 2>&1 | head -20", timeout=10)
