#!/usr/bin/env python3
"""Full integration test for webhook receiver system.

Steps:
1. Start the Flask webhook server on port 9000
2. Test health endpoint
3. Test webhook endpoint with various payloads
4. Verify kanban board was written
5. Verify dispatcher logs
"""
import json
import os
import signal
import subprocess
import time
import urllib.error
import urllib.request

BASE = "http://localhost:9000"
ROOT = "/opt/data/quickkitai_mvp"

# Load webhook secret from config
valid_secret = ""
config_path = os.path.join(ROOT, "config", "twenty.yaml")
if os.path.isfile(config_path):
    with open(config_path) as f:
        for line in f:
            if line.strip().startswith("api_key:"):
                valid_secret = line.split(":", 1)[1].strip().strip('"').strip("'")
                break

print(f"Using webhook secret: {valid_secret[:15]}..." if valid_secret else "No secret found")

# Start server
print("\n=== Starting Webhook Server ===")
proc = subprocess.Popen(
    ["python3", os.path.join(ROOT, "webhook_receiver.py")],
    cwd=ROOT,
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
)
print(f"Server PID: {proc.pid}")

# Wait for ready
for i in range(15):
    try:
        resp = urllib.request.urlopen(f"{BASE}/health", timeout=2)
        data = json.loads(resp.read())
        print(f"Server ready! Health: {resp.status} {data}")
        break
    except Exception as e:
        if i == 0:
            print(f"Waiting for server... ({e})", end="")
        else:
            print(".", end="")
        time.sleep(1)
else:
    print("\nFAILED: Server did not start")
    proc.kill()
    exit(1)

def req(method, path, data=None, headers=None):
    url = f"{BASE}{path}"
    body = json.dumps(data).encode() if data else None
    hdrs = {"Content-Type": "application/json"}
    if headers:
        hdrs.update(headers)
    request = urllib.request.Request(url, data=body, headers=hdrs, method=method)
    try:
        resp = urllib.request.urlopen(request, timeout=5)
        return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())
    except Exception as e:
        return None, str(e)

# 1. Health check
print("\n=== Test 1: Health Check ===")
status, data = req("GET", "/health")
print(f"  {status} {data}")
assert status == 200, "Health check failed"
assert data["status"] == "healthy", "Unexpected health status"

# 2. Root status
print("\n=== Test 2: Root Status ===")
status, data = req("GET", "/")
print(f"  {status}")
assert status == 200

# 3. Webhook — no secret → 401
print("\n=== Test 3: Webhook — No Secret (Expect 401) ===")
status, data = req("POST", "/webhook/twenty", {"event": "lead.created", "record": {"id": "1"}})
print(f"  {status} {data}")
assert status == 401, f"Expected 401, got {status}"

# 4. Webhook — wrong secret → 401
print("\n=== Test 4: Webhook — Wrong Secret (Expect 401) ===")
status, data = req("POST", "/webhook/twenty", {"event": "lead.created", "record": {"id": "1"}},
                   {"X-Webhook-Secret": "this-is-wrong"})
print(f"  {status} {data}")
assert status == 401, f"Expected 401, got {status}"

# 5. Webhook — empty body → 400
print("\n=== Test 5: Webhook — Empty Body (Expect 400) ===")
status, data = req("POST", "/webhook/twenty", {},
                   {"X-Webhook-Secret": valid_secret})
print(f"  {status} {data}")
assert status == 400, f"Expected 400, got {status}"

# 6. Webhook — valid lead.created → 200
print("\n=== Test 6: Webhook — lead.created ===")
status, data = req("POST", "/webhook/twenty",
    {"event": "lead.created", "record": {"id": "lead-123", "name": "Acme Corp", "email": "info@acme.com"}},
    {"X-Webhook-Secret": valid_secret})
print(f"  {status} {data}")
assert status == 200, f"Expected 200, got {status}"
assert data["status"] == "received", f"Unexpected status: {data}"
assert data["event"] == "lead.created"

# 7. Webhook — valid deal.stage.updated → 200
print("\n=== Test 7: Webhook — deal.stage.updated ===")
status, data = req("POST", "/webhook/twenty",
    {"event": "deal.stage.updated", "record": {"id": "deal-456", "stage": "qualified", "amount": 50000}},
    {"X-Webhook-Secret": valid_secret})
print(f"  {status} {data}")
assert status == 200, f"Expected 200, got {status}"

# 8. Webhook — valid followup.due → 200
print("\n=== Test 8: Webhook — followup.due ===")
status, data = req("POST", "/webhook/twenty",
    {"event": "followup.due", "record": {"id": "task-789", "due_date": "2026-07-20", "assigned_to": "sales"}},
    {"X-Webhook-Secret": valid_secret})
print(f"  {status} {data}")
assert status == 200, f"Expected 200, got {status}"

# 9. Verify kanban board
print("\n=== Test 9: Verify Kanban Board ===")
board_path = os.path.join(ROOT, "kanban_board.json")
try:
    with open(board_path) as f:
        board = json.load(f)
    tasks = board.get("tasks", [])
    print(f"  Tasks: {len(tasks)}")
    for t in tasks:
        print(f"    - {t['id']}: event={t['event_type']} agent={t['agent']} status={t['status']}")
    assert len(tasks) >= 3, f"Expected >=3 tasks, got {len(tasks)}"
except FileNotFoundError:
    print("  FAILED: kanban_board.json not found!")
    raise AssertionError("kanban_board.json not found")

# 10. Verify dispatcher logs
print("\n=== Test 10: Verify Dispatcher Logs ===")
log_path = os.path.join(ROOT, "logs", "kanban_dispatcher.log")
try:
    with open(log_path) as f:
        log_content = f.read()
    dispatch_lines = [l for l in log_content.splitlines() if "DISPATCH:" in l]
    print(f"  Dispatch entries: {len(dispatch_lines)}")
    for l in dispatch_lines[-5:]:
        print(f"    {l}")
    assert len(dispatch_lines) >= 3, f"Expected >=3 dispatches, got {len(dispatch_lines)}"
except FileNotFoundError:
    print("  FAILED: kanban_dispatcher.log not found!")
    raise AssertionError("kanban_dispatcher.log not found")

# 11. Verify webhook logs
print("\n=== Test 11: Verify Webhook Logs ===")
wh_log_path = os.path.join(ROOT, "logs", "webhook.log")
try:
    with open(wh_log_path) as f:
        wh_content = f.read()
    print(f"  Webhook log size: {len(wh_content)} chars")
    print(f"  Last lines:")
    for l in wh_content.splitlines()[-3:]:
        print(f"    {l}")
except FileNotFoundError:
    print("  WARNING: webhook.log not yet created (Flask may buffer)")
    # Not a hard failure — Flask may not have flushed yet

# Cleanup
print("\n=== Cleanup ===")
proc.send_signal(signal.SIGINT)
proc.wait(timeout=5)
print("Server stopped")

print("\n" + "=" * 60)
print("✓ ALL TESTS PASSED!")
print("=" * 60)
