# IMPLEMENT PLAN - QuickKitAI Safety Governance (P1 FIRST)
# User said "implement karo" = approval #1 of 3 (per §21 rule).
# Will start ONLY after approval #2 + #3.

## PHASE P1 (critical safety - do first, then test thoroughly)
### P1.1 Approval Gate (doc 6)
- Add `requires_approval` field to agent def + dashboard toggle
- Dangerous actions (publish/delete/send/connect) → confirm dialog
- Double-approval for destructive (doc 6)
- BACKEND: /api/agents/{name}/action with approval check
- FRONTEND: confirm modal on dangerous buttons
- TEST: try delete without approval → blocked; with approve → works

### P1.2 Emergency Kill+Rotate (doc 17,19)
- Extend stop switch → also rotate YouTube/creds
- BACKEND: /api/agents/{name}/kill+rotate
- FRONTEND: red "KILL" button in detail panel
- TEST: click kill → agent stops + key rotated + log

### P1.3 Audit Log Panel (doc 22,24)
- BACKEND: /api/audit/log append on every agent action
- FRONTEND: new "Audit" page + per-agent log tab
- TEST: do 3 actions → see 3 logs with who/what/when/result

## PHASE P2 (medium)
### P2.1 Cost Budget + Breaker (doc 17)
- vault per-agent budget; /api/cost checks; auto-stop at 90%
### P2.2 Scope Field (doc 3,5)
- agent create gets allowed/forbidden tasks; enforced in auto-matcher
### P2.3 Content Safety Scan (doc 15)
- pre-publish scan: hate/fraud/PII keywords → block

## PHASE P3 (later)
### P3.1 Policy Store /api/policy (doc 23,25)
### P3.2 Monthly cron audit → Telegram (doc 22)
### P3.3 Per-client VPS isolation (doc 4) - extend JWT

## TEST PROTOCOL (per user: "bariki me test")
For EVERY feature:
1. Unit: backend endpoint returns correct status
2. Integration: frontend button triggers backend
3. Negative: blocked action actually blocked
4. Live browser: real click on dashboard, screenshot proof
5. Voice report after each phase

## ROLLOUT
P1 → test ×3 (local+container+external) → voice report → user check
P2 → test ×3 → voice report
P3 → test ×3 → voice report
Git commit + push after each phase. Backup before each.

## NOT TOUCH (per user rule)
- No changes to live website until 3x approved
- This plan is the proposal; code starts after approval #2+#3
