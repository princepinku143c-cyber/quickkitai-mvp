#!/usr/bin/env python3
"""QuickKitAI REMAINING TESTS — UI-path backend verification + edge interactions."""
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
    return ok

results = []

# ===== 1. SKILLS UI-PATH: add then remove (round-trip) =====
d, _ = post("/api/agents/sales/skills", {"skill": "research", "action": "add"})
sk = [x.get("name") if isinstance(x, dict) else x for x in d.get("skills", [])]
results.append(t("skill_add_research", "research" in sk, str(sk)))
d, _ = post("/api/agents/sales/skills", {"skill": "research", "action": "remove"})
sk = [x.get("name") if isinstance(x, dict) else x for x in d.get("skills", [])]
results.append(t("skill_remove_research", "research" not in sk, str(sk)))

# ===== 2. CRM: create + list (UI path) =====
d, _ = post("/api/crm/deals", {"name": "Remaining Test Deal", "value": 5000, "company": "Test Inc", "stage": "new"})
results.append(t("crm_create_deal", "error" not in d, str(d)[:80]))
d, _ = get("/api/crm")
results.append(t("crm_list", "error" not in d, f"companies={d.get('company_count')} contacts={d.get('contact_count')}"))

# ===== 3. FACTORY: create + delete round-trip =====
custom = f"remain_{int(time.time())%100000}"
d, _ = post("/api/agents/create", {"name": custom, "module": "custom", "description": "remaining test"}, base=M)
results.append(t("factory_create", d.get("status")=="created" or d.get("agent",{}).get("name")==custom, str(d.get("status"))))
d, _ = get(f"/api/agents/{custom}", base=M)
results.append(t("factory_get", "error" not in d, str(d.get("name"))))
d, code = post(f"/api/agents/{custom}/delete", {}, base=M)
# delete via DELETE method
try:
    req = urllib.request.Request(M+f"/api/agents/{custom}/delete", method="DELETE")
    with urllib.request.urlopen(req, timeout=8) as r: code = r.status
except Exception as e: code = getattr(e, 'code', 0)
results.append(t("factory_delete", code in (200, 204), f"code={code}"))

# ===== 4. PERMISSIONS: grant + read back =====
d, _ = post("/api/agents/sales/permissions", {"permission": "telegram"})
results.append(t("perm_grant", d.get("success")==True or "error" not in d, str(d)[:60]))
d, _ = get("/api/permissions")
results.append(t("perm_list", "error" not in d, f"agents={len(d.get('permissions', d.get('matrix', [])))}"))

# ===== 5. MESSAGING: status + test =====
d, _ = get("/api/messaging/status")
tg = d.get("telegram", {}) if isinstance(d, dict) else {}
results.append(t("messaging_status", isinstance(d, dict) and "telegram" in d, f"telegram_configured={tg.get('configured')}"))
d, _ = post("/api/messaging/test", {"channel": "telegram", "message": "test"})
results.append(t("messaging_test", "error" not in d, str(d)[:60]))

# ===== 6. SETTINGS: keys save (masked) + read =====
d, _ = get("/api/settings/keys")
results.append(t("settings_keys_get", "error" not in d, str(d)[:60]))
d, _ = post("/api/settings/keys", {"agent": "sales", "key_name": "test_key", "value": "testval"})
results.append(t("settings_keys_set", d.get("success")==True or "error" not in d, str(d)[:60]))

# ===== 7. ONBOARDING / CONSENT =====
d, _ = post("/api/gap/consent/grant", {"client": "test_client", "policy": "agreement_v1"})
results.append(t("consent_grant", "error" not in d, str(d)[:60]))
d, _ = get("/api/gap/consent/status?client=test_client")
results.append(t("consent_status", "error" not in d, str(d)[:60]))

# ===== 8. WORKFLOW: generate + CRUD =====
d, _ = get("/api/factory/workflows")
n = len(d) if isinstance(d, list) else len(d.get("workflows", [])) if isinstance(d, dict) else 0
results.append(t("workflow_list", "error" not in (d if isinstance(d, dict) else {}), f"n={n}"))

# ===== 9. SAFETY RULES count =====
d, _ = get("/api/safety/rules")
n = len(d.get("rules", [])) if isinstance(d.get("rules"), list) else -1
results.append(t("safety_rules", n >= 20, f"n={n}"))

# ===== 10. AUDIT logs =====
d, _ = get("/api/audit/logs")
results.append(t("audit_logs", "error" not in d, str(d)[:60]))

pass_count = sum(1 for x in results if x)
print(f"\n=== FINAL: PASS={pass_count} FAIL={len(results)-pass_count} (TOTAL {len(results)}) ===")
