#!/usr/bin/env python3
"""Deploy updated agent_manager.py to VPS and test it."""
import json, urllib.request, hmac, hashlib, base64, os

IP = "200.97.174.111"
SECRET = "269fa8a81890ce71333a8a1a8dde0c9989214549f87e722e35a4e81c4aee5a19"
LOCAL_AM = "/opt/data/quickkitai_mvp/agent_manager.py"

def wh(command, timeout=30):
    url = f"http://{IP}:9001/deploy"
    payload = {"action": "exec", "command": command, "timeout": timeout}
    body = json.dumps(payload).encode()
    sig = "sha256=" + hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json", "X-Signature": sig})
    try:
        r = urllib.request.urlopen(req, timeout=timeout + 10)
        return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return {"success": False, "error": f"HTTP {e.code}: {e.read().decode()[:300]}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

# Step 1: Deploy the updated agent_manager.py
print("=" * 60)
print("Deploying updated agent_manager.py to VPS")
print("=" * 60)

with open(LOCAL_AM, "rb") as f:
    content = f.read()
encoded = base64.b64encode(content).decode()

r = wh(f"echo '{encoded}' | base64 -d > /opt/data/quickkitai_mvp/agent_manager.py && chmod 755 /opt/data/quickkitai_mvp/agent_manager.py && wc -l /opt/data/quickkitai_mvp/agent_manager.py", timeout=30)
print(f"Deploy: {r.get('out','')[:200]}")
print(f"Error: {r.get('err','')[:100]}")

# Step 2: Verify the file is there
r = wh("head -5 /opt/data/quickkitai_mvp/agent_manager.py && echo '---' && wc -l /opt/data/quickkitai_mvp/agent_manager.py", timeout=10)
print(f"\nVerification: {r.get('out','')[:300]}")

# Step 3: Stop the old agent manager if running
print("\n" + "=" * 60)
print("Stopping old agent manager...")
print("=" * 60)
r = wh("pkill -f agent_manager.py 2>/dev/null; sleep 1; echo 'Killed'", timeout=10)
print(f"Kill: {r.get('out','')[:100]}")

# Step 4: Start the new agent manager
print("\n" + "=" * 60)
print("Starting new agent manager on port 8087...")
print("=" * 60)
r = wh("cd /opt/data/quickkitai_mvp && nohup python3 agent_manager.py --port 8087 > logs/agent_manager.log 2>&1 &", timeout=10)
print(f"Start: 'nohup python3 agent_manager.py --port 8087 ... &'")

# Step 5: Wait and check
import time
time.sleep(3)

r = wh("curl -s http://localhost:8087/health 2>&1 | head -5", timeout=10)
print(f"\nHealth: {r.get('out','')[:200]}")
