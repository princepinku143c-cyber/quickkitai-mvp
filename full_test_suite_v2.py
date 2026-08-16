#!/usr/bin/env python3
"""QuickKitAI 4-ROUND FULL TEST SUITE (v2 — includes Hermes-style pages)"""
import json, urllib.request, urllib.error, time

B = "http://127.0.0.1:8803"
M = "http://127.0.0.1:8087"

def post(url, body, base=B):
    req = urllib.request.Request(base+url, data=json.dumps(body).encode(), headers={"Content-Type":"application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=10) as r: return json.loads(r.read()), r.status
    except urllib.error.HTTPError as e: return json.loads(e.read()), e.code
    except Exception as e: return {"error": str(e)[:80]}, 0

def get(url, base=B):
    try:
        with urllib.request.urlopen(base+url, timeout=10) as r: return json.loads(r.read()), r.status
    except urllib.error.HTTPError as e: return json.loads(e.read()), e.code
    except Exception as e: return {"error": str(e)[:80]}, 0

def t(name, ok, detail=""):
    row = {"name": name, "pass": ok, "detail": detail}
    print(("PASS" if ok else "FAIL") + " | " + name + (" | " + detail if detail else ""))
    return row

CUSTOM = f"t4agent_{int(time.time())%100000}"

results = []
for round_no in range(1, 5):
    print(f"\n=== ROUND {round_no}/4 ===")
    r = []
    # Unique agent name per round (avoid "already exists")
    CUSTOM = f"t4agent_{int(time.time())%100000}_{round_no}"
    # 1. Factory create
    d, _ = post("/api/agents/create", {"name": CUSTOM, "module": "custom", "description": "4-round test"}, base=M)
    r.append(t("factory_create", d.get("status")=="created" or d.get("agent",{}).get("name")==CUSTOM, f"status={d.get('status')}"))
    # 2. Task create
    d, _ = post(f"/api/agents/{CUSTOM}/task", {"event": "process_task", "payload": {"test": True}}, base=M)
    r.append(t("task_create", "error" not in d or d.get("status")!="error", str(d)[:60]))
    # 3. Permissions grant
    d, _ = post(f"/api/agents/{CUSTOM}/permissions", {"permission": "telegram"})
    r.append(t("perm_grant", d.get("success")==True or "error" not in d, str(d)[:60]))
    # 4. Content scan (spam must block) — use 'text' field
    d, _ = post("/api/content/scan", {"text": "spam all users now buy now"})
    r.append(t("content_scan_spam_block", d.get("blocked")==True or d.get("status")=="blocked" or d.get("fraud")==True, str(d)[:60]))
    # 5. Content scan (clean must pass) — use 'text' field
    d, _ = post("/api/content/scan", {"text": "hello client, here is your report"})
    r.append(t("content_scan_clean_pass", not (d.get("blocked")==True), str(d)[:60]))
    # 6. Cost add
    d, _ = post("/api/cost/add", {"agent": CUSTOM, "amount": 5.0})
    r.append(t("cost_add", "error" not in d, str(d)[:60]))
    # 7. Rate check
    d, _ = get("/api/rate/check?agent=youtube")
    r.append(t("rate_check", "error" not in d, str(d)[:60]))
    # 8. Agent start
    d, _ = post(f"/api/agents/{CUSTOM}/start", {}, base=M)
    r.append(t("agent_start", d.get("success")==True or d.get("instance_created")==True or d.get("health_check",{}).get("importable")==True, str(d)[:60]))
    # 9. Agent stop
    d, _ = post(f"/api/agents/{CUSTOM}/stop", {}, base=M)
    r.append(t("agent_stop", d.get("success")==True or "error" not in d, str(d)[:60]))
    # 10. Kill+Rotate
    d, _ = post(f"/api/agents/{CUSTOM}/kill", {})
    r.append(t("kill_rotate", "error" not in d, str(d)[:60]))
    # 11. Workflows
    d, _ = get("/api/workflows")
    r.append(t("workflows", "error" not in d, f"n={len(d.get('workflows',[]))}"))
    # 12. Agent health
    d, _ = get("/api/agents/youtube", base=M)
    r.append(t("agent_health", d.get("health_ok")==True or d.get("importable")==True, str(d.get('importable'))))
    # 13. Skills catalog
    d, _ = get("/api/skills")
    r.append(t("skills_catalog", len(d.get("skills",[])) >= 10, f"n={len(d.get('skills',[]))}"))
    # 14. NEW: Sessions API
    d, _ = get("/api/sessions")
    r.append(t("sessions_api", "error" not in d, f"n={len(d.get('sessions',[]))}"))
    # 15. NEW: Files API
    d, _ = get("/api/files")
    r.append(t("files_api", len(d.get("files",[])) > 0, f"n={len(d.get('files',[]))}"))
    # 16. NEW: Cron API
    d, _ = get("/api/cron")
    r.append(t("cron_api", "error" not in d, f"n={len(d.get('cron',[]))}"))
    # 17. NEW: Models API
    d, _ = get("/api/models")
    r.append(t("models_api", len(d.get("models",[])) >= 4, f"n={len(d.get('models',[]))}"))
    # 18. CRM companies
    d, _ = get("/api/crm")
    r.append(t("crm_data", "error" not in d, f"companies={d.get('company_count')} contacts={d.get('contact_count')}"))
    results.append(r)

pass_count = sum(1 for r in results for x in r if x["pass"])
total = sum(len(r) for r in results)
print(f"\n=== FINAL: PASS={pass_count} FAIL={total-pass_count} (TOTAL {total}) ===")
print("VERDICT: " + ("GREEN - 4/4 ROUNDS CLEAN" if pass_count == total else "RED - ISSUES FOUND"))
