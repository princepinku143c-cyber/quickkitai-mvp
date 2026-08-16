#!/usr/bin/env python3
"""Test full agent manager API flow on VPS."""
import json, urllib.request, hmac, hashlib, time

IP = "200.97.174.111"
SECRET = "269fa8a81890ce71333a8a1a8dde0c9989214549f87e722e35a4e81c4aee5a19"
BASE = "http://200.97.174.111"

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
        return {"success": False, "error": f"HTTP {e.code}: {e.read().decode()[:500]}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

print("=" * 60)
print("TEST 1: List all agents (should be 14, all stopped)")
print("=" * 60)
r = wh("curl -s http://localhost:8087/api/agents | python3 -m json.tool 2>&1 | head -40", timeout=10)
print(r.get('out','')[:1000])

print("\n" + "=" * 60)
print("TEST 2: Start sales agent")
print("=" * 60)
r = wh("curl -s -X POST http://localhost:8087/api/agents/sales/start 2>&1", timeout=15)
try:
    result = json.loads(r.get('out',''))
    print(f"  Success: {result.get('success')}")
    print(f"  Module: {result.get('module')}")
    print(f"  Class: {result.get('class')}")
    print(f"  Output: {result.get('output','')[:200]}")
    print(f"  Message: {result.get('message')}")
    if not result.get('success'):
        print(f"  Error: {result.get('error')}")
except:
    print(f"  Raw: {r.get('out','')[:500]}")

print("\n" + "=" * 60)
print("TEST 3: Start intel agent")
print("=" * 60)
r = wh("curl -s -X POST http://localhost:8087/api/agents/intel/start 2>&1", timeout=15)
try:
    result = json.loads(r.get('out',''))
    print(f"  Success: {result.get('success')}")
    print(f"  Output: {result.get('output','')[:200]}")
    if not result.get('success'):
        print(f"  Error: {result.get('error')}")
except:
    print(f"  Raw: {r.get('out','')[:500]}")

print("\n" + "=" * 60)
print("TEST 4: Start ops agent")
print("=" * 60)
r = wh("curl -s -X POST http://localhost:8087/api/agents/ops/start 2>&1", timeout=15)
try:
    result = json.loads(r.get('out',''))
    print(f"  Success: {result.get('success')}")
    print(f"  Output: {result.get('output','')[:200]}")
except:
    print(f"  Raw: {r.get('out','')[:500]}")

print("\n" + "=" * 60)
print("TEST 5: Start planner agent")
print("=" * 60)
r = wh("curl -s -X POST http://localhost:8087/api/agents/planner/start 2>&1", timeout=15)
try:
    result = json.loads(r.get('out',''))
    print(f"  Success: {result.get('success')}")
    print(f"  Output: {result.get('output','')[:200]}")
except:
    print(f"  Raw: {r.get('out','')[:500]}")

print("\n" + "=" * 60)
print("TEST 6: Start all other agents (security, twenty_client, learning, etc)")
print("=" * 60)
for agent_name in ["security", "twenty_client", "learning_system", "self_healing", "advanced_memory", "agent_memory", "approval_system", "agent_monitor", "agent_registry", "event_bus", "swarm_coordinator", "task_queue"]:
    r = wh(f"curl -s -X POST http://localhost:8087/api/agents/{agent_name}/start 2>&1", timeout=15)
    try:
        result = json.loads(r.get('out',''))
        ok = "✓" if result.get('success') else "✗"
        out = result.get('output','')[:80] or result.get('error','')[:80]
        print(f"  {ok} {agent_name}: {out}")
    except:
        print(f"  ? {agent_name}: {r.get('out','')[:80]}")

print("\n" + "=" * 60)
print("TEST 7: List all agents with status")
print("=" * 60)
r = wh("curl -s http://localhost:8087/api/agents | python3 -c \"import sys,json; d=json.load(sys.stdin); [print(f'  {a[\\\"name\\\"]:<20} status={a.get(\\\"status\\\",\\\"?\\\"):<10} health={a.get(\\\"health_ok\\\",\\\"?\\\")}') for a in d.get('agents',{}).values()]\" 2>&1", timeout=10)
print(r.get('out','')[:1000] if r.get('success') else r.get('error','')[:200])

print("\n" + "=" * 60)
print("TEST 8: Prometheus metrics")
print("=" * 60)
r = wh("curl -s http://localhost:8087/metrics 2>&1", timeout=10)
if r.get('success'):
    lines = r.get('out','').split('\n')
    # Show just the status values
    for line in lines:
        if 'quickkitai_agent_status' in line and not line.startswith('#'):
            print(f"  {line}")
else:
    print(f"  Error: {r.get('error','')[:200]}")

print("\n" + "=" * 60)
print("TEST 9: GET single agent details")
print("=" * 60)
r = wh("curl -s http://localhost:8087/api/agents/sales 2>&1", timeout=10)
try:
    result = json.loads(r.get('out',''))
    print(f"  Name: {result.get('name')}")
    print(f"  Status: {result.get('status')}")
    print(f"  Health OK: {result.get('health_ok')}")
    print(f"  File exists: {result.get('file_exists')}")
    print(f"  Importable: {result.get('importable')}")
    print(f"  Total starts: {result.get('total_starts')}")
except:
    print(f"  Raw: {r.get('out','')[:500]}")

print("\n" + "=" * 60)
print("TEST 10: Service health")
print("=" * 60)
r = wh("curl -s http://localhost:8087/health 2>&1", timeout=10)
print(f"  Health: {r.get('out','')[:200]}")

print("\n" + "=" * 60)
print("ALL TESTS COMPLETE")
print("=" * 60)
