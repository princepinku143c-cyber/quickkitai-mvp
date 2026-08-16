#!/usr/bin/env python3
"""
QuickKitAI - Full Regression Test Suite (P1+P2+P3)
Runs ALL features, reports PASS/FAIL. No mocks.
"""
import urllib.request, json, sys

BASE = "http://127.0.0.1:8803"
AMGR = "http://127.0.0.1:8087"

def post(path, data):
    req = urllib.request.Request(BASE + path, data=json.dumps(data).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        r = urllib.request.urlopen(req, timeout=8)
        return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())

def get(path, base=BASE):
    try:
        r = urllib.request.urlopen(base + path, timeout=8)
        return r.status, json.loads(r.read())
    except Exception as e:
        return 0, {"error": str(e)[:80]}

results = []
def check(name, cond, detail=""):
    results.append((name, "PASS" if cond else "FAIL", detail))
    print(f"[{'PASS' if cond else 'FAIL'}] {name} {detail}")

print("===== P1 REGRESSION =====")
# Audit
s, d = post("/api/audit/log", {"agent": "regtest", "action": "verify", "actor": "prince"})
check("P1 Audit write", s == 200 and "id" in d, str(s))
# Approval gate block
s, d = post("/api/agents/youtube/action", {"action": "publish"})
check("P1 Approval BLOCK (no approval)", d.get("blocked") is True, str(d.get("reason", ""))[:40])
# Approval gate pass
s, d = post("/api/agents/youtube/action", {"action": "publish", "approval": "double"})
check("P1 Approval PASS (double)", d.get("dispatched") is True, str(s))
# Kill
s, d = post("/api/agents/youtube/kill", {})
check("P1 Kill+Rotate", d.get("killed") is True, str(s))

print("===== P2 REGRESSION =====")
# Cost (use fresh agent to avoid state pollution)
AG="costtest"
post("/api/cost/set", {"agent": AG, "budget": 100})
s, d = post("/api/cost/add", {"agent": AG, "amount": 85})
check("P2 Cost WARN@85%", d.get("action") == "WARN", f"{d.get('pct')}%")
s, d = post("/api/cost/add", {"agent": AG, "amount": 20})
check("P2 Cost HALT@105%", d.get("action") == "HALT" and d.get("halted"), str(d.get("pct")))
# Scope
s, d = post("/api/scope/check", {"agent": "youtube", "task": "spam 500 people"})
check("P2 Scope BLOCK spam", d.get("allowed") is False, str(d.get("reason", ""))[:30])
# Content
s, d = post("/api/content/scan", {"text": "guaranteed profit ponzi"})
check("P2 Content BLOCK fraud", d.get("blocked") is True, str(d.get("reasons"))[:30])
s, d = post("/api/content/scan", {"text": "our product is great"})
check("P2 Content ALLOW clean", d.get("safe") is True, str(s))

print("===== P3 REGRESSION =====")
# Policy
s, d = get("/api/policy")
check("P3 Policy store live", d.get("rules", {}).get("approval_required") is True, str(s))
# Safety rules
s, d = get("/api/safety/rules")
check("P3 Safety 27 enforced", d.get("enforced") == 27 and len(d.get("p3_pending", [])) == 0, f"enf={d.get('enforced')}")
# client_scope
s, d = get(f"/api/agents/youtube", base=AMGR)
check("P3 client_scope present", d.get("client_scope") == "admin", str(d.get("client_scope")))
# Monthly audit
import subprocess
out = subprocess.run([sys.executable, "agents/monthly_audit.py"], capture_output=True, text=True, cwd="/opt/data/quickkitai_mvp", timeout=15)
check("P3 Monthly audit gen", "QUICKKITAI MONTHLY" in out.stdout, f"rc={out.returncode}")

print("\n===== SUMMARY =====")
passed = sum(1 for r in results if r[1] == "PASS")
failed = sum(1 for r in results if r[1] == "FAIL")
print(f"TOTAL: {len(results)} | PASS: {passed} | FAIL: {failed}")
for n, st, det in results:
    if st == "FAIL":
        print(f"  FAIL: {n} -> {det}")
sys.exit(1 if failed else 0)
