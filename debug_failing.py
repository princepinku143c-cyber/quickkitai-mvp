#!/usr/bin/env python3
"""Debug specific failing agent tests."""
import json, urllib.request, hmac, hashlib, base64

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
    except urllib.error.HTTPError as e:
        return {"success": False, "error": e.read().decode()[:500]}
    except Exception as e:
        return {"success": False, "error": str(e)}

def run(code, timeout=30):
    encoded = base64.b64encode(code.encode()).decode()
    r = wh(f"cd /opt/data/quickkitai_mvp && python3 -c \"$(echo '{encoded}' | base64 -d)\" 2>&1", timeout=timeout)
    return r

tests = {
    "AdvancedMemory": """
import sys; sys.path.insert(0,'.')
from agents.advanced_memory import AdvancedMemory
a = AdvancedMemory()
print('Created')
try:
    a.store('test','episodic','This is a test memory')
    print('Stored')
except Exception as e:
    print('STORE_ERR:', e)
try:
    r = a.recall('test','episodic')
    print('Recall:', str(r)[:100])
except Exception as e:
    print('RECALL_ERR:', e)
""",
    "TaskQueue": """
import sys; sys.path.insert(0,'.')
from agents.task_queue import TaskQueue
a = TaskQueue()
print('Created')
try:
    a.enqueue('test_task', {'param':'value'})
    print('Enqueued')
except Exception as e:
    print('ENQUEUE_ERR:', e)
try:
    t = a.dequeue()
    print('Dequeued:', str(t)[:100])
except Exception as e:
    print('DEQUEUE_ERR:', e)
""",
    "AgentRegistry": """
import sys; sys.path.insert(0,'.')
from agents.agent_registry import AgentRegistry
a = AgentRegistry()
print('Created')
try:
    a.register('test_agent', {'type':'test'})
    print('Registered')
except Exception as e:
    print('REG_ERR:', e)
try:
    r = a.get('test_agent')
    print('Get:', str(r)[:100])
except Exception as e:
    print('GET_ERR:', e)
""",
    "ToolRegistry": """
import sys; sys.path.insert(0,'.')
from agents.tool_registry import ToolRegistry
a = ToolRegistry()
print('Created')
try:
    a.register('test_tool', lambda x: x)
    print('Registered')
except Exception as e:
    print('REG_ERR:', e)
try:
    r = a.list_tools()
    print('Tools:', str(r)[:100])
except Exception as e:
    print('LIST_ERR:', e)
""",
    "ApprovalSystem": """
import sys; sys.path.insert(0,'.')
from agents.approval_system import ApprovalSystem
a = ApprovalSystem()
print('Created')
try:
    req_id = a.request_approval('test_action', {'detail':'test'})
    print('Request:', req_id)
except Exception as e:
    print('REQ_ERR:', e)
    import traceback; traceback.print_exc()
"""
}

for name, code in tests.items():
    print(f"\n=== {name} ===")
    r = run(code, timeout=15)
    print(f"  OUT: {r.get('out','')[:500]}")
    print(f"  ERR: {r.get('err','')[:200]}")
