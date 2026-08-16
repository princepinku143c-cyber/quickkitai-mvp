#!/usr/bin/env python3
"""Test all agents with actual handle_event calls on VPS."""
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
        return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return {"success": False, "error": f"HTTP {e.code}: {e.read().decode()[:300]}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

def run_python(code, timeout=30):
    """Run Python code on VPS and return output."""
    encoded = base64.b64encode(code.encode()).decode()
    r = wh(f"cd /opt/data/quickkitai_mvp && python3 -c \"$(echo '{encoded}' | base64 -d)\"", timeout=timeout)
    return r

# Test each major agent with handle_event
tests = [
    ("SalesAgent", """
import sys; sys.path.insert(0,'.')
from agents.sales_agent import SalesAgent
a = SalesAgent()
r = a.handle_event('lead.created', {'id':'L001','name':'TestLead','email':'t@t.com'}, 't1')
print('SALES_OK:', str(r)[:200])
"""),
    ("IntelAgent", """
import sys; sys.path.insert(0,'.')
from agents.intel_agent import IntelAgent
a = IntelAgent()
r = a.handle_event('deal.updated', {'id':'D001','amount':50000,'company':'Acme'}, 't1')
print('INTEL_OK:', str(r)[:200])
"""),
    ("OpsAgent", """
import sys; sys.path.insert(0,'.')
from agents.ops_agent import OpsAgent
a = OpsAgent()
r = a.handle_event('followup.due', {'id':'F001','task':'Call client'}, 't1')
print('OPS_OK:', str(r)[:200])
"""),
    ("PlannerAgent", """
import sys; sys.path.insert(0,'.')
from agents.planner_agent import PlannerAgent
a = PlannerAgent()
r = a.handle_event('plan.create', {'goal':'Increase sales','resources':{}}, 't1')
print('PLANNER_OK:', str(r)[:200])
"""),
    ("LearningEngine", """
import sys; sys.path.insert(0,'.')
from agents.learning_system import LearningEngine
a = LearningEngine()
print('LE_OK: object created')
"""),
    ("Security", """
import sys; sys.path.insert(0,'.')
from agents.security import APIKeyManager, RateLimiter
akm = APIKeyManager()
rl = RateLimiter()
print('SEC_OK: objects created')
"""),
    ("SelfHealing", """
import sys; sys.path.insert(0,'.')
from agents.self_healing import CircuitBreaker, HealthMonitor
cb = CircuitBreaker('test')
hm = HealthMonitor()
print('SH_OK: objects created')
"""),
    ("AdvancedMemory", """
import sys; sys.path.insert(0,'.')
from agents.advanced_memory import AdvancedMemory
a = AdvancedMemory()
a.store('test','episodic','This is a test memory')
r = a.recall('test','episodic')
print('MEM_OK:', str(r)[:100])
"""),
    ("AgentMemory", """
import sys; sys.path.insert(0,'.')
from agents.agent_memory import AgentMemory
a = AgentMemory()
a.set('test_key','test_value')
r = a.get('test_key')
print('AMEM_OK:', r)
"""),
    ("EventBus", """
import sys; sys.path.insert(0,'.')
from agents.event_bus import EventBus
a = EventBus()
a.publish('test.event', {'data':'hello'})
print('EBUS_OK: event published')
"""),
    ("TaskQueue", """
import sys; sys.path.insert(0,'.')
from agents.task_queue import TaskQueue
a = TaskQueue()
a.enqueue('test_task', {'param':'value'})
print('TQ_OK: task enqueued')
"""),
    ("AgentRegistry", """
import sys; sys.path.insert(0,'.')
from agents.agent_registry import AgentRegistry
a = AgentRegistry()
a.register('test_agent', {'type':'test'})
r = a.get('test_agent')
print('REG_OK:', str(r)[:100])
"""),
    ("SwarmCoordinator", """
import sys; sys.path.insert(0,'.')
from agents.swarm_coordinator import SwarmCoordinator
a = SwarmCoordinator()
r = a.handle_event('test.event', {'data':'hello'}, source='test')
print('SWARM_OK:', str(r)[:200])
"""),
    ("ToolRegistry", """
import sys; sys.path.insert(0,'.')
from agents.tool_registry import ToolRegistry
a = ToolRegistry()
a.register('test_tool', lambda x: x)
print('TOOLREG_OK: tool registered')
"""),
    ("ApprovalSystem", """
import sys; sys.path.insert(0,'.')
from agents.approval_system import ApprovalSystem
a = ApprovalSystem()
req_id = a.request_approval('test_action', {'detail':'test'})
print('APPROVAL_OK: request', req_id)
"""),
]

print("=" * 60)
print("TESTING ALL AGENTS ON VPS")
print("=" * 60)

all_ok = True
for name, code in tests:
    r = run_python(code, timeout=30)
    ok = r.get("success", False)
    out = r.get("out", "").strip()
    err = r.get("err", "").strip()
    status = "✓" if ok else "✗"
    if not ok:
        all_ok = False
    # Extract first meaningful line
    lines = [l for l in out.split("\n") if l.strip() and not l.startswith(" WARNING") and not l.startswith(" /")]
    display = lines[0][:100] if lines else (err[:100] if err else "?")
    print(f"  {status} {name}: {display}")

print(f"\n{'=' * 60}")
print(f"RESULT: {'ALL TESTS PASSED ✓' if all_ok else 'SOME TESTS FAILED ✗'}")
print(f"{'=' * 60}")
