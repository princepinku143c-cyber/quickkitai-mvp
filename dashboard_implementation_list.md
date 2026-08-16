# Dashboard Implementation List - from "Project Off: Hermes Documentation" (Prince Pinku)
# Maps all 27 doc sections -> exact QuickKitAI dashboard features/modules to ADD.
# STATUS: LIST ONLY. No code until 3x user approval.

## GROUP A: AUTH & ACCESS (doc 4, 14, 23, 24)
1. Login/Auth module - already have, add: 2FA toggle (doc 14)
2. Role Management - admin/client roles, per-client isolation (doc 4, 23)
3. Workspace Management - separate client workspace, no cross-access (doc 23, 24: "client data isolated")
4. Secrets Vault UI - store API keys/tokens, NEVER frontend (doc 24: "token kabhi frontend me nahi")
5. Plugin Manager - allowlist only, remove unused (doc 24: "plugins allowlist only")

## GROUP B: WORKFLOW & APPROVAL (doc 3, 6, 9, 16)
6. Workflow Builder - already have, add: goal/input/output/deadline/approval fields (doc 16)
7. Approval Queue - central queue for: publish/delete/overwrite/send/create account/connect 3rd-party/paid/scrape/modify live/change DNS-billing-creds (doc 6)
8. Double-Approval Gate - for destructive/irreversible/costly/customer-data/legal (doc 6)
9. Change Management Flow - plan->approve->apply->verify->rollback UI (doc 9)

## GROUP C: SAFETY & MONITORING (doc 2, 5, 15, 17, 18)
10. Content Safety Scanner - block hate/fraud/impersonation/defamation before publish (doc 5, 15)
11. Allowed/Forbidden Task Config - per agent (doc 5)
12. Cost Monitor + Budget - per-client/per-workflow cap, auto-stop on threshold (doc 17)
13. Emergency Stop Button - global pause + credential rotate (doc 17, 19)
14. Incident Log - wrong content/cost spike/token leak/bad deploy/overwrite (doc 18)

## GROUP D: COMPLIANCE & AUDIT (doc 7, 11, 12, 20, 22)
15. Quality Review Gate - human review before "final" (doc 11)
16. Communication Guard - force "draft/suggest" not "final/published" (doc 12)
17. Legal Safety Flag - expert review for compliance topics (doc 13)
18. Client Onboarding SOP Form - name/type/allowed/forbidden/budget/sensitivity/retention (doc 20)
19. Client Agreement Text - acceptance record (doc 21)
20. Monthly Audit Checklist - workflows/plugins/perms/tokens/backup/logs/cost (doc 22)
21. Audit Logs Viewer - who/what/when/approval/result/rollback (doc 22, 24)

## GROUP E: RECOVERY & POLICY (doc 8, 19, 23, 25)
22. Backup/Restore Module - auto-backup before major change, version note (doc 8)
23. Recovery Wizard - root cause/revoke/restore/fix/update (doc 19)
24. Policy Center - central policy store, all rules editable (doc 23, 25)
25. Notifications - alert on unusual spend/incident/emergency (doc 23)
26. Client History - per-client activity timeline (doc 23)
27. Golden Rules Enforcer - 10 hard rules as system constraints (doc 25, 27)

## ALREADY BUILT (cross-check)
- Start/Stop switch (covers part of doc 17)
- MCP status (doc 23 module 6 partial)
- Memory % (doc 22 quality input)
- API Keys mgmt (doc 23 module 7 partial)
- Auto-skills (doc 3 scope helper)

TOTAL NEW FEATURES TO ADD: 27 (one per doc section, grouped A-E)
