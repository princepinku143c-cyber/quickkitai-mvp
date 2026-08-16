# Research notes for QuickKitAI Safety PDF (enterprise-grade, 2026)
## From user doc questions → mapped to professional controls

USER DOC QUESTIONS (verbatim intent):
- "client ke liye kya sab set karun rules on hermes ki mere upar kuch risk na aaye"
- "mere sara kam acche se ho jaye"
- "koi aisa illegal kam na ho"
- "koi aisa loss na ho"
- "koi aisa kam without ho matlab mistake na ho"
=> Translate to: Risk mitigation, Legal compliance, Loss prevention, Error/mistake prevention, Full task success.

PROFESSIONAL CONTROLS (web research 2026):

### A. Risk Mitigation (client protection)
- NIST AI RMF: Govern / Map / Measure / Manage
- OECD AI Principles (46+ countries)
- ISO 42001 (auditable AI governance cert)
- US Treasury FS AI RMF (230 control objectives, financial)
- Agent Risk Management = identify/analyze/mitigate agent risk like human workforce

### B. Illegal Activity Prevention
- Content Safety: no hate/fraud/impersonation/defamation (from doc)
- OWASP LLM01 Prompt Injection (top vuln 3 yrs, +340% surge 2026)
- OWASP LLM02 Sensitive Disclosure (PII redaction)
- OWASP LLM05 Improper Output Handling (validate+block)
- OWASP LLM08 Vector/Embedding (RAG indirect injection)
- No unauthorized scraping/phishing/spam/malware/cracking
- MITRE ATLAS mapping (AML.T0080-T0086)

### C. Financial Loss Prevention
- Per-agent + per-workflow spend ceilings w/ circuit breakers (Revenium)
- Halt/escalate at threshold, not after overrun
- Approval for financial >$100 (HITL default)
- Cost budget + monthly limit (from doc)
- Shadow AI costs $670k more/breach, +10 days containment

### D. Mistake / Error Prevention
- Human-in-the-Loop tiers: T1 Fully Supervised, T2 Constrained, T3 Broad
- Always-approve: deploy prod, external comms, financial>$100, delete, change priv
- 30-min approval window → escalate to kill-switch
- Output schema/bounding: validate tool-call args vs schema
- Pre-publish human review (from doc: "draft/suggest" not "final")
- Error handling: stop → review → fix → rerun (from doc)

### E. Incident Response (when something goes wrong)
- 5 phases: Detect → Contain → Eradicate → Recover → Postmortem
- P0-P3 severity; P1 contain <1hr (pre-auth) vs 3-5hr (no playbook)
- Containment: revoke creds, rotate keys, disable agent identity, quarantine RAG, rollback model
- Evidence: append-only signed ledger, hashes (CISA)
- EU AI Act Art 73 reporting

### F. Accountability / Traceability
- Model Cards (Mitchell/Gebru 2018), Data Cards, System Cards, Policy Cards (arxiv 2510.24383)
- W3C PROV provenance graph (agent→data→agent)
- Audit trail: who/what/when/approval/result/rollback + why-trail (reasoning+citations)
- Immutability required for compliance

### G. Data Compliance
- GDPR: data minimization, right-to-deletion, encryption rest+transit
- PCI-DSS: financial data
- HIPAA: BAA, minimum necessary
- No secrets in logs; no blind memory storage (from doc)

### H. Access / Blast Radius
- Least privilege: agent gets only needed systems/data
- Authorization in downstream system, NEVER trust LLM
- Ring-fencing (restrict to FAQ DB etc)
- Per-client VPS isolation (from doc)
- Decommission: revoke creds, dispose memory, remove registry (prevent orphan backdoors)

### I. Continuous Assurance
- Red-team agents continuously (adversarial sim)
- Re-baseline MITRE ATLAS monthly
- Monthly review (from doc): integrations/perms/credits/backups
- 277 days avg detect time → monitor drift + cost spikes
