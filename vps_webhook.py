#!/usr/bin/env python3
"""Call VPS webhook exec endpoint using HMAC auth."""
import sys
import json
import urllib.request
import base64
import os
import hmac
import hashlib

VPS = os.environ.get("VPS_WEBHOOK_URL", "").rstrip("/")
SECRET = os.environ.get("VPS_WEBHOOK_SECRET", "")

def exec_cmd(command, timeout=30):
    """Execute a command on VPS via webhook with HMAC auth."""
    if not VPS or not SECRET:
        return {"success": False, "error": "VPS_WEBHOOK_URL and VPS_WEBHOOK_SECRET are required"}
    payload = {"action": "exec", "command": command, "timeout": timeout}
    body = json.dumps(payload).encode()
    sig = "sha256=" + hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest()
    req = urllib.request.Request(
        f"{VPS}/deploy",
        data=body,
        headers={
            "Content-Type": "application/json",
            "X-Signature": sig
        },
        method="POST"
    )
    try:
        resp = urllib.request.urlopen(req, timeout=timeout + 10)
        result = json.loads(resp.read().decode())
        return result
    except urllib.error.HTTPError as e:
        return {"success": False, "error": f"HTTP {e.code}: {e.read().decode()[:200]}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

def deploy_file(local_path, remote_path):
    """Base64 encode a file and deploy to VPS via webhook exec."""
    print(f"  Deploying: {local_path} -> {remote_path}")
    if not os.path.exists(local_path):
        return {"success": False, "error": f"Local file not found: {local_path}"}
    with open(local_path, "rb") as f:
        content = f.read()
    encoded = base64.b64encode(content).decode()
    # Write via base64 decode
    cmd = f"mkdir -p $(dirname {remote_path}) && echo '{encoded}' | base64 -d > {remote_path} && chmod 644 {remote_path}"
    return exec_cmd(cmd)

def test_import(module_path):
    """Test importing an agent module on VPS."""
    return exec_cmd(
        f"cd /opt/data/quickkitai_mvp && python3 -c \"import sys; sys.path.insert(0,'.'); import importlib; m=importlib.import_module('{module_path}'); print('IMPORT_OK:', m.__name__ if hasattr(m,'__name__') else '?'); print('DIR:', [x for x in dir(m) if not x.startswith('_')][:20])\"",
        timeout=30
    )

if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else "help"
    
    if action == "exec":
        cmd = sys.argv[2]
        print(json.dumps(exec_cmd(cmd), indent=2))
    
    elif action == "deploy":
        local = sys.argv[2]
        remote = sys.argv[3]
        print(json.dumps(deploy_file(local, remote), indent=2))
    
    elif action == "bulk-deploy":
        """Deploy multiple files from a manifest file."""
        manifest = sys.argv[2]
        with open(manifest) as f:
            pairs = [line.strip().split("|") for line in f if line.strip() and not line.startswith("#")]
        for local_file, remote_file in pairs:
            r = deploy_file(local_file.strip(), remote_file.strip())
            ok = "✓" if r.get("success") else "✗"
            print(f"  {ok} {remote_file}: {r.get('out','')[:100] if r.get('success') else r.get('error','')[:100]}")
    
    elif action == "test-import":
        module = sys.argv[2]
        print(json.dumps(test_import(module), indent=2))
    
    elif action == "check":
        r = exec_cmd("hostname && ls -la /opt/data/quickkitai_mvp/ 2>/dev/null && echo '---' && ls -la /opt/data/quickkitai_mvp/agents/ 2>/dev/null && echo '---' && ls -la /opt/data/quickkitai_mvp/agents_adk/ 2>/dev/null")
        print(json.dumps(r, indent=2))
    
    else:
        print("Usage: vps_webhook.py [exec|deploy|bulk-deploy|test-import|check] [args...]")
