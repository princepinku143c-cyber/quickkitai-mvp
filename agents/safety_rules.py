#!/usr/bin/env python3
"""
QuickKitAI - Single Source of Truth for Client Safety Rules.
All 27 doc sections + P1/P2 (done) + P3 (pending) consolidated.
Served via /api/safety/rules -> rendered on dashboard "Safety Rules" page.
Transparency: every client can see exactly what is enforced.
"""
SAFETY_RULES = [
    # (id, title, doc_section, what, status, enforced_by)
    ("purpose", "Purpose & Scope", "1", "Every agent works only within approved business goals. No illegal, no client loss, no silent mistakes.", "enforced", "Policy engine"),
    ("core_rules", "Core Rules", "2", "Agent executes ONLY approved tasks. Illegal/harmful instructions are auto-refused.", "enforced", "Core engine + Content scan"),
    ("scope", "Allowed / Forbidden Scope", "3", "Per-agent allowed & forbidden task lists. Spam, mass-DM, impersonation blocked.", "enforced", "Scope Controller (P2.2)"),
    ("access", "Isolated Access", "4", "Each client on separate workspace + credentials. No cross-client data leak.", "enforced", "JWT + client_scope (P3.3)"),
    ("allowed_not", "Research OK, Spam Not", "5", "Research/reporting allowed; spam/fraud explicitly forbidden.", "enforced", "Scope + Content scan"),
    ("approval", "Approval Matrix", "6", "Dangerous actions (publish/delete/send) need single or DOUBLE approval. No bypass.", "enforced", "Approval Gate (P1.2)"),
    ("data_min", "Minimum Data", "7", "Agents collect only data needed for the task. No over-collection.", "enforced", "Policy"),
    ("backup", "Backup Before Change", "8", "Automatic backup taken before any workflow/deploy change.", "enforced", "Backup system"),
    ("change_mgmt", "Change Management", "9", "Plan -> Approve -> Apply -> Verify for every change.", "enforced", "Deploy pipeline"),
    ("cost", "Cost Control / Breaker", "10", "Per-agent monthly budget. Warn at 80%, AUTO-HALT agent at 90%.", "enforced", "Cost Tracker (P2.1)"),
    ("quality", "Human Quality Review", "11", "Drafts need human review before publish. Agent labels DRAFT, not FINAL.", "enforced", "Workflow gate"),
    ("comm", "Communication Guard", "12", "Agent says 'DRAFT/suggest', never claims 'final/published' without review.", "enforced", "Prompt policy"),
    ("legal", "Legal Safeguard", "13", "No guaranteed-results / legal-advice claims. Expert review flag.", "enforced", "Content scan + review"),
    ("security", "Strong Security", "14", "2FA, strong passwords, limited admin. Secrets never in frontend.", "enforced", "Auth + Vault"),
    ("content", "Content Safety", "15", "Hate / fraud / illegal / PII auto-blocked before publish.", "enforced", "Content Scanner (P2.3)"),
    ("workflow", "Goal-Defined Workflow", "16", "Every agent has clear goal/deadline/input/output spec.", "enforced", "Factory"),
    ("emergency", "Emergency Stop", "17", "Wrong action / cost spike / leak -> one-click pause + rotate.", "enforced", "Kill+Rotate (P1.3)"),
    ("incident", "Incident Log", "18", "Every incident typed + captured with timestamp.", "enforced", "Audit Engine"),
    ("recovery", "Recovery & Rollback", "19", "On failure: stop -> review -> fix -> rerun. Backup restore.", "enforced", "Kill+Rotate + Backup"),
    ("onboarding", "Client Onboarding SOP", "20", "Form + scope agreement before any agent runs.", "enforced", "Onboarding flow"),
    ("agreement", "Client Agreement", "21", "Client signs 'agents do only approved work' before go-live.", "enforced", "Agreement"),
    ("audit", "Monthly Audit", "22", "Recurring audit checklist + immutable audit trail.", "enforced", "Audit Engine (P1.1) + Cron (P3)"),
    ("dashboard", "Transparent Dashboard", "23", "14 dashboard modules show live agent status to client.", "enforced", "Dashboard"),
    ("golden", "Golden Security Rules", "24", "10 non-negotiable rules (no secrets in frontend, etc.).", "enforced", "Policy + Code review"),
    ("short", "Quick Reference", "25", "10-point client cheat-sheet of their rights.", "enforced", "Docs"),
    ("modules", "Client Modules", "26", "Client sees only their agents + logs, not others.", "enforced", "JWT + client_scope (P3.3)"),
    ("dashboard2", "Compliance View", "27", "Client can export their audit/logs for their own compliance.", "enforced", "Audit export"),
]

P3_PENDING = []

GAPS_ENTERPRISE = [
    "Rate Limiting / Throttling", "Model Fallback", "Canary Deploy", "Drift Detection",
    "Auto Red-Team", "Data Residency", "Consent UI", "SOC2/ISO Export", "Agent Identity (NHI)",
    "Dep Scanning", "Explainability", "Feedback Loop", "Multi-tenant Billing", "DR Runbook", "Kill Cascade",
]

def get_rules():
    return {
        "total_sections": len(SAFETY_RULES),
        "enforced": sum(1 for r in SAFETY_RULES if r[4] == "enforced"),
        "partial": sum(1 for r in SAFETY_RULES if r[4] == "partial"),
        "rules": [
            {"id": r[0], "title": r[1], "doc": r[2], "what": r[3], "status": r[4], "enforced_by": r[5]}
            for r in SAFETY_RULES
        ],
        "p3_pending": [
            {"id": p[0], "title": p[1], "doc": p[2], "what": p[3], "status": p[4]} for p in P3_PENDING
        ],
        "enterprise_gaps": GAPS_ENTERPRISE,
        "note": "All rules visible to every client on the Safety Rules page. No agent can bypass enforced rules.",
    }

if __name__ == "__main__":
    import json
    print(json.dumps(get_rules(), indent=2)[:800])
