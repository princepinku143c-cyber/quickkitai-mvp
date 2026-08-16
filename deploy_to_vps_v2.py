#!/usr/bin/env python3
"""Deploy all agent files from local to VPS and test them."""
import json
import urllib.request
import hmac
import hashlib
import base64
import os
import sys

IP = "200.97.174.111"
SECRET = "269fa8a81890ce71333a8a1a8dde0c9989214549f87e722e35a4e81c4aee5a19"
BASE = "/opt/data/quickkitai_mvp"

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

def deploy_file(local_path, remote_path):
    """Base64 encode a file and deploy it."""
    if not os.path.exists(local_path):
        return {"success": False, "error": f"LOCAL NOT FOUND: {local_path}"}
    with open(local_path, "rb") as f:
        content = f.read()
    encoded = base64.b64encode(content).decode()
    cmd = f"mkdir -p $(dirname {remote_path}) && echo '{encoded}' | base64 -d > {remote_path} && chmod 644 {remote_path} && echo 'DEPLOYED:{remote_path}'"
    return wh(cmd, timeout=30)

def test_agent(module_path, test_code):
    """Test an agent module on VPS by importing it and running a basic test."""
    code_b64 = base64.b64encode(test_code.encode()).decode()
    cmd = f"cd {BASE} && python3 -c \"$(echo '{code_b64}' | base64 -d)\""
    return wh(cmd, timeout=30)

# ========== STEP 1: Create directories ==========
print("=" * 60)
print("STEP 1: Creating directories on VPS")
print("=" * 60)
dirs = [
    f"{BASE}/agents/",
    f"{BASE}/agents_adk/youtube/",
    f"{BASE}/agents_adk/seo/",
    f"{BASE}/agents_adk/onboarding/",
    f"{BASE}/agents_adk/reporting/",
    f"{BASE}/config/",
]
for d in dirs:
    r = wh(f"mkdir -p {d} && echo 'CREATED:{d}'", timeout=10)
    ok = "✓" if r.get("success") else "✗"
    print(f"  {ok} {d}: {r.get('out','')[:50] if r.get('success') else r.get('error','')[:50]}")

# ========== STEP 2: Deploy config files ==========
print("\n" + "=" * 60)
print("STEP 2: Deploying config files")
print("=" * 60)
config_files = [
    ("config/twenty.yaml", f"{BASE}/config/twenty.yaml"),
]
for local_name, remote_path in config_files:
    local_path = os.path.join("/opt/data/quickkitai_mvp", local_name)
    r = deploy_file(local_path, remote_path)
    ok = "✓" if r.get("success") else "✗"
    print(f"  {ok} {remote_path}: {r.get('out','')[:50] if r.get('success') else r.get('error','')[:50]}")

# ========== STEP 3: Deploy all agent .py files ==========
print("\n" + "=" * 60)
print("STEP 3: Deploying agent .py files")
print("=" * 60)

agent_files = [
    # agents/ directory
    ("agents/__init__.py", f"{BASE}/agents/__init__.py"),
    ("agents/base_agent.py", f"{BASE}/agents/base_agent.py"),
    ("agents/sales_agent.py", f"{BASE}/agents/sales_agent.py"),
    ("agents/intel_agent.py", f"{BASE}/agents/intel_agent.py"),
    ("agents/ops_agent.py", f"{BASE}/agents/ops_agent.py"),
    ("agents/planner_agent.py", f"{BASE}/agents/planner_agent.py"),
    ("agents/learning_system.py", f"{BASE}/agents/learning_system.py"),
    ("agents/security.py", f"{BASE}/agents/security.py"),
    ("agents/self_healing.py", f"{BASE}/agents/self_healing.py"),
    ("agents/twenty_client.py", f"{BASE}/agents/twenty_client.py"),
    ("agents/advanced_memory.py", f"{BASE}/agents/advanced_memory.py"),
    ("agents/agent_memory.py", f"{BASE}/agents/agent_memory.py"),
    ("agents/tool_registry.py", f"{BASE}/agents/tool_registry.py"),
    ("agents/tool_calendar.py", f"{BASE}/agents/tool_calendar.py"),
    ("agents/tool_email.py", f"{BASE}/agents/tool_email.py"),
    ("agents/tool_whatsapp.py", f"{BASE}/agents/tool_whatsapp.py"),
    ("agents/approval_system.py", f"{BASE}/agents/approval_system.py"),
    ("agents/agent_monitor.py", f"{BASE}/agents/agent_monitor.py"),
    ("agents/agent_registry.py", f"{BASE}/agents/agent_registry.py"),
    ("agents/event_bus.py", f"{BASE}/agents/event_bus.py"),
    ("agents/swarm_coordinator.py", f"{BASE}/agents/swarm_coordinator.py"),
    ("agents/task_queue.py", f"{BASE}/agents/task_queue.py"),
    # agents_adk/ directory
    ("agents_adk/youtube/agent.py", f"{BASE}/agents_adk/youtube/agent.py"),
    ("agents_adk/seo/agent.py", f"{BASE}/agents_adk/seo/agent.py"),
    ("agents_adk/onboarding/agent.py", f"{BASE}/agents_adk/onboarding/agent.py"),
    ("agents_adk/reporting/agent.py", f"{BASE}/agents_adk/reporting/agent.py"),
]

success_count = 0
fail_count = 0
for local_name, remote_path in agent_files:
    local_path = os.path.join("/opt/data/quickkitai_mvp", local_name)
    r = deploy_file(local_path, remote_path)
    ok = "✓" if r.get("success") else "✗"
    short_out = r.get('out','')[:80] if r.get('success') else r.get('error','')[:80]
    print(f"  {ok} {local_name}: {short_out}")
    if r.get("success"):
        success_count += 1
    else:
        fail_count += 1

print(f"\n  Deployed: {success_count} OK, {fail_count} FAILED")

# ========== STEP 4: Verify files on VPS ==========
print("\n" + "=" * 60)
print("STEP 4: Verifying deployed files on VPS")
print("=" * 60)
r = wh(f"echo '=== AGENTS ===' && ls -la {BASE}/agents/*.py | wc -l && echo '=== ADK ===' && ls -la {BASE}/agents_adk/*/agent.py 2>&1 && echo '=== CONFIG ===' && ls -la {BASE}/config/", timeout=10)
print(f"  {r.get('out','')[:500]}")

# ========== STEP 5: Test imports ==========
print("\n" + "=" * 60)
print("STEP 5: Testing agent imports on VPS")
print("=" * 60)

import_tests = [
    ("agents.__init__", ""),
    ("agents.base_agent", ""),
    ("agents.sales_agent", "from agents.sales_agent import SalesAgent; a=SalesAgent(); r=a.handle_event('test',{'name':'Test'},'t1'); print('SALES:',str(r)[:200])"),
    ("agents.intel_agent", "from agents.intel_agent import IntelAgent; a=IntelAgent(); r=a.handle_event('test',{'name':'Test'},'t1'); print('INTEL:',str(r)[:200])"),
    ("agents.ops_agent", "from agents.ops_agent import OpsAgent; a=OpsAgent(); r=a.handle_event('test',{'name':'Test'},'t1'); print('OPS:',str(r)[:200])"),
    ("agents.planner_agent", "from agents.planner_agent import PlannerAgent; a=PlannerAgent(); r=a.handle_event('test',{'name':'Test'},'t1'); print('PLANNER:',str(r)[:200])"),
    ("agents.learning_system", "from agents.learning_system import LearningSystem; a=LearningSystem(); print('LEARNING_SYSTEM:',str(dir(a))[:100])"),
    ("agents.security", "from agents.security import SecurityManager; a=SecurityManager(); print('SECURITY:',str(dir(a))[:100])"),
    ("agents.self_healing", "from agents.self_healing import SelfHealing; a=SelfHealing(); print('SELF_HEALING:',str(dir(a))[:100])"),
    ("agents.twenty_client", "from agents.twenty_client import TwentyClient; print('TWENTY_CLIENT: imported')"),
    ("agents.advanced_memory", "from agents.advanced_memory import AdvancedMemory; a=AdvancedMemory(); print('ADVANCED_MEMORY:',str(dir(a))[:100])"),
    ("agents.agent_memory", "from agents.agent_memory import AgentMemory; a=AgentMemory(); print('AGENT_MEMORY:',str(dir(a))[:100])"),
    ("agents.tool_registry", "from agents.tool_registry import ToolRegistry; a=ToolRegistry(); print('TOOL_REGISTRY:',str(dir(a))[:100])"),
    ("agents.approval_system", "from agents.approval_system import ApprovalSystem; print('APPROVAL_SYSTEM: imported')"),
    ("agents.agent_monitor", "from agents.agent_monitor import AgentMonitor; print('AGENT_MONITOR: imported')"),
    ("agents.agent_registry", "from agents.agent_registry import AgentRegistry; a=AgentRegistry(); print('AGENT_REGISTRY:',str(dir(a))[:100])"),
    ("agents.event_bus", "from agents.event_bus import EventBus; a=EventBus(); print('EVENT_BUS:',str(dir(a))[:100])"),
    ("agents.swarm_coordinator", "from agents.swarm_coordinator import SwarmCoordinator; a=SwarmCoordinator(); print('SWARM_COORDINATOR:',str(dir(a))[:100])"),
    ("agents.task_queue", "from agents.task_queue import TaskQueue; a=TaskQueue(); print('TASK_QUEUE:',str(dir(a))[:100])"),
]

for module_name, test_code in import_tests:
    if test_code:
        r = test_agent(module_name, test_code)
    else:
        r = wh(f"cd {BASE} && python3 -c \"import sys; sys.path.insert(0,'.'); import {module_name}; print('IMPORT_OK: {module_name}')\"", timeout=15)
    
    ok = "✓" if r.get("success") else "✗"
    out_text = r.get('out', '')[:100].strip()
    if not out_text and not r.get("success"):
        out_text = r.get('error', '')[:100]
    print(f"  {ok} {module_name}: {out_text}")

print("\n=== DEPLOYMENT COMPLETE ===")
