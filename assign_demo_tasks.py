#!/usr/bin/env python3
"""Assign easy demo tasks to ALL core agents via real UI API path."""
import json, urllib.request, time

M = "http://127.0.0.1:8087"
B = "http://127.0.0.1:8803"

def post(url, body, base=M):
    req = urllib.request.Request(base+url, data=json.dumps(body).encode(), headers={"Content-Type":"application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=10) as r: return json.loads(r.read())
    except Exception as e: return {"error": str(e)[:60]}

# Get all agents
req = urllib.request.Request(M+"/api/agents")
with urllib.request.urlopen(req, timeout=10) as r:
    data = json.loads(r.read())
agents = data.get("agents", {})
if isinstance(agents, dict) and isinstance(agents.get("agents"), dict):
    agents = agents["agents"]

# Easy task per agent (skip test/utility agents)
skip = {"task", "youtube", "demo", "security", "self_healing", "twenty_client", "agent_memory", "advanced_memory", "learning_system", "universal_sales"}
tasks = {
    "sales": "Prepare a welcome email template for new client",
    "marketing": "Draft one social media post about AI automation",
    "support": "Create a FAQ answer for 'how do I reset password'",
    "seo": "List 3 keywords for an AI agency website",
    "research": "Summarize why AI agents help small business",
    "ops": "Prepare a task reminder list for weekly review",
    "intel": "Note 3 market signals for AI SaaS industry",
    "geo": "List top 3 cities for local SEO in India",
    "gsc": "Suggest 3 queries to track for quickkitai.com",
    "crm": "List next best action for 3 leads",
    "crm_sync": "Check for duplicate contacts and report",
    "lead_intake": "Create intake checklist for new lead",
    "onboarding": "Draft onboarding email for new client",
    "analytics": "Summarize what metrics matter for client demo",
    "conversion": "List 3 conversion improvements for landing page",
    "content": "Suggest one blog topic about multi-agent AI",
    "planning": "Create 3-step plan for client kickoff",
    "reporting": "Outline weekly client report structure",
    "linkedin_growth": "Draft one LinkedIn connection request",
    "probe_xyz": "Say hello test",
    "testagent_debug1": "Say hello test",
}

done = 0
fails = []
for name, info in agents.items():
    if name in skip:
        continue
    task = tasks.get(name, f"Say hello and confirm you are operational")
    r = post(f"/api/agents/{name}/task", {"event": "process_task", "payload": {"prompt": task, "priority": "high"}, "priority": 1})
    if r.get("status") in ("ok", "queued") or "error" not in r:
        done += 1
        print(f"  ✅ {name}: {task[:40]}...")
    else:
        fails.append(name)
        print(f"  ❌ {name}: {str(r)[:60]}")

print(f"\n=== TASKS ASSIGNED: {done} OK, {len(fails)} fail ===")
if fails: print("fails:", fails)
