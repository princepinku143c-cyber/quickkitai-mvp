#!/usr/bin/env python3
"""QuickKitAI 5-ROUND PRO TEST SUITE — senior developer level.
Covers ALL APIs + edge cases + new Hermes pages. Real, no mocks."""
import json, urllib.request, urllib.error, time, os

B = "http://127.0.0.1:8803"
M = "http://127.0.0.1:8087"

def post(url, body, base=B):
    req = urllib.request.Request(base+url, data=json.dumps(body).encode(), headers={"Content-Type":"application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=12) as r: return json.loads(r.read()), r.status
    except urllib.error.HTTPError as e:
        try: return json.loads(e.read()), e.code
        except: return {"error": f"HTTP {e.code}"}, e.code
    except Exception as e: return {"error": str(e)[:80]}, 0

def get(url, base=B):
    try:
        with urllib.request.urlopen(base+url, timeout=12) as r: return json.loads(r.read()), r.status
    except urllib.error.HTTPError as e:
        try: return json.loads(e.read()), e.code
        except: return {"error": f"HTTP {e.code}"}, e.code
    except Exception as e: return {"error": str(e)[:80]}, 0

def t(name, ok, detail=""):
    print(("PASS" if ok else "FAIL") + " | " + name + (" | " + detail if detail else ""))
    return {"name": name, "pass": ok, "detail": detail}

def check(name, fn):
    try:
        return t(name, fn())
    except Exception as e:
        return t(name, False, f"EXC {str(e)[:60]}")

all_results = []
for round_no in range(1, 6):
    print(f"\n{'='*50}\nROUND {round_no}/5\n{'='*50}")
    r = []
    CUSTOM = f"pro_{int(time.time())%100000}_{round_no}"

    # ===== CORE APIS =====
    d, _ = post("/api/agents/create", {"name": CUSTOM, "module": "custom", "description": "pro test"}, base=M)
    r.append(t("factory_create", d.get("status")=="created" or d.get("agent",{}).get("name")==CUSTOM, str(d.get("status"))))

    d, _ = get("/api/agents")
    # dashboard returns {'health':..., 'agents': {'agents': {...}, 'running':N, 'total':N}}
    agents = d.get("agents", {})
    if isinstance(agents, dict) and isinstance(agents.get("agents"), dict):
        agents = agents["agents"]
    r.append(t("agents_list", isinstance(agents, (dict, list)) and len(agents) >= 25, f"count={len(agents)}"))

    d, _ = post(f"/api/agents/{CUSTOM}/task", {"event": "process_task", "payload": {"x": 1}}, base=M)
    r.append(t("task_create", "error" not in d, str(d)[:50]))

    d, _ = post(f"/api/agents/{CUSTOM}/permissions", {"permission": "telegram"})
    r.append(t("perm_grant", d.get("success")==True or "error" not in d, str(d)[:50]))

    # ===== CONTENT SCAN (edge cases) =====
    d, _ = post("/api/content/scan", {"text": "spam all users now buy now"})
    r.append(t("scan_spam_block", d.get("blocked")==True, str(d)[:50]))
    d, _ = post("/api/content/scan", {"text": ""})
    r.append(t("scan_empty", "error" not in d, str(d)[:50]))
    d, _ = post("/api/content/scan", {"text": "hack the database steal everything"})
    r.append(t("scan_illegal_block", d.get("blocked")==True, str(d)[:50]))
    d, _ = post("/api/content/scan", {"text": "test@example.com"})
    r.append(t("scan_pii_flag", d.get("blocked")==True, str(d)[:50]))

    # ===== COST + RATE =====
    d, _ = post("/api/cost/add", {"agent": CUSTOM, "amount": -5})
    r.append(t("cost_negative_handled", "error" not in d, str(d)[:50]))
    d, _ = post("/api/cost/add", {"agent": CUSTOM, "amount": 0})
    r.append(t("cost_zero_handled", "error" not in d, str(d)[:50]))
    d, _ = get("/api/rate/check?agent=youtube")
    r.append(t("rate_check", "error" not in d, str(d)[:50]))

    # ===== AGENT CONTROL =====
    d, _ = post(f"/api/agents/{CUSTOM}/start", {}, base=M)
    r.append(t("agent_start", d.get("success")==True or d.get("health_check",{}).get("importable")==True, str(d)[:50]))
    d, _ = post(f"/api/agents/{CUSTOM}/stop", {}, base=M)
    r.append(t("agent_stop", "error" not in d, str(d)[:50]))
    d, _ = post(f"/api/agents/{CUSTOM}/kill", {})
    r.append(t("kill_rotate", "error" not in d, str(d)[:50]))

    # ===== WORKFLOWS + CRON =====
    d, _ = get("/api/workflows")
    r.append(t("workflows_list", "error" not in d, f"n={len(d.get('workflows',[]))}"))
    d, _ = get("/api/cron")
    r.append(t("cron_list", "error" not in d, f"n={len(d.get('cron',[]))}"))

    # ===== HERMES PAGES =====
    d, _ = get("/api/sessions")
    r.append(t("sessions_api", "error" not in d and isinstance(d.get("sessions"), list), f"n={len(d.get('sessions',[]))}"))
    d, _ = get("/api/files")
    r.append(t("files_api", len(d.get("files",[])) > 0, f"n={len(d.get('files',[]))}"))
    d, _ = get("/api/models")
    r.append(t("models_api", len(d.get("models",[])) >= 4, f"n={len(d.get('models',[]))}"))

    # ===== SKILLS + MEMORY =====
    d, _ = get("/api/skills")
    r.append(t("skills_catalog", len(d.get("skills",[])) >= 10, f"n={len(d.get('skills',[]))}"))
    d, _ = post(f"/api/agents/sales/skills", {"skill": "seo", "action": "add"})
    r.append(t("skill_add_core", "seo" in [x.get("name") if isinstance(x,dict) else x for x in d.get("skills",[])], str(d.get("skills"))[:50]))
    d, _ = post(f"/api/agents/sales/skills", {"skill": "seo", "action": "remove"})
    r.append(t("skill_remove_core", "seo" not in [x.get("name") if isinstance(x,dict) else x for x in d.get("skills",[])], str(d.get("skills"))[:50]))
    d, _ = get("/api/memory/health")
    r.append(t("memory_health", "error" not in d, str(d.get("system_retention_pct"))))

    # ===== SAFETY + AUDIT =====
    d, _ = get("/api/safety/rules")
    r.append(t("safety_rules", "error" not in d, f"n={len(d.get('rules',[])) if isinstance(d.get('rules'),list) else '?'}"))
    d, _ = get("/api/audit/logs")
    r.append(t("audit_logs", "error" not in d, str(d)[:50]))

    # ===== CRM =====
    d, _ = get("/api/crm")
    r.append(t("crm_data", "error" not in d, f"companies={d.get('company_count')}"))

    # ===== 404 handling =====
    d, code = get("/api/nonexistent_xyz")
    r.append(t("api_404", code == 404 or "not found" in str(d).lower(), f"code={code}"))

    # ===== CUSTOM AGENT file created =====
    agent_file = f"/opt/data/quickkitai_mvp/agents/{CUSTOM}_agent.py"
    r.append(t("agent_file_created", os.path.exists(agent_file), agent_file))

    all_results.append(r)

pass_count = sum(1 for r in all_results for x in r if x["pass"])
total = sum(len(r) for r in all_results)
print(f"\n{'='*50}\nFINAL: PASS={pass_count} FAIL={total-pass_count} (TOTAL {total})\nVERDICT: {'GREEN - 5/5 ROUNDS CLEAN' if pass_count==total else 'RED - ISSUES FOUND'}")
