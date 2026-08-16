# FULL ROADMAP AFTER DEEP TEST

## PHASE A: Deep Test + Optimize (abhi - 30 min)
- Round 1-4 try-off (upar plan)
- Glitch fix + backup
- STATUS: governance 27/27 solid

## PHASE B: Enterprise Gaps (15 items - separate, doc me nahi the)
Priority order:
1. Rate Limiting / Throttling  (cost/safety cap per agent) - MEDIUM
2. Model Fallback            (LLM down -> switch) - HIGH
3. Canary Deploy            (safe rollout) - LOW
4. Drift Detection          (behavior change alert) - MEDIUM
5. Auto Red-Team           (attack sim) - LOW
6. Data Residency          (EU/US data location) - HIGH (GDPR)
7. Consent UI              (explicit permission) - MEDIUM
8. SOC2/ISO Export         (certifier proof) - MEDIUM
9. Agent Identity (NHI)    (non-human identity) - MEDIUM
10. Dep Scanning           (vuln libs) - MEDIUM
11. Explainability         (why action) - LOW
12. Feedback Loop          (learn from human) - LOW
13. Multi-tenant Billing   (per-client invoice) - MEDIUM
14. DR Runbook             (disaster recover) - HIGH
15. Kill Cascade           (one kill -> children) - MEDIUM

## PHASE C: Client-Facing Polish
- Onboarding SOP flow (doc 20) in UI
- Client Agreement sign (doc 21) in UI
- Per-client dashboard view (client_scope enforce in FE)
- Monthly audit auto-Telegram (wire gateway)

## PHASE D: Scale
- Multi-VPS template (client_vps_setup.sh) deploy
- Load test 50 agents
- Monitoring (Uptime Kuma alerts)

## DECISION NEEDED FROM YOU
After deep test, bolna:
- Gap se start karein (konse priority?) ya
- Client polish ya
- Scale?
