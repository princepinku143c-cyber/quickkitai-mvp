# QuickKitAI Real-Estate Agency Production Roadmap

> **Status:** LOCKED BASELINE — implementation must follow these phases and gates.
>
> **Goal:** Build and prove a production-grade real-estate AI agency system before exposing it to paying clients.

**Architecture:** Use Hermes/QuickKitAI as the controlled orchestration layer. Keep deterministic business truth in structured databases; use semantic memory only for context/personalization. Every external action must be authenticated, auditable, retryable, tenant-safe, and independently verified.

**Operating rule:** Build and test first in an isolated `agency-test` tenant with synthetic records. No client data, real WhatsApp delivery, CRM writes, calendar booking, or public MCP exposure until the relevant gate is approved.

---

## 1. Non-negotiable production definition

An agent is production-ready only when it has:

1. A real trigger (event, schedule, or user request).
2. A bounded goal and deterministic success criteria.
3. Allowed tools with least-privilege access.
4. Structured state and tenant/client namespace.
5. Verified external action result, not merely a generated response.
6. Retry, timeout, duplicate prevention, and human escalation.
7. Audit trace with timestamp, agent, input, action, result, and record IDs.
8. Recovery behavior after restart or dependency outage.
9. Evaluation tests covering happy paths, failures, safety, and data isolation.

Agent count, source files, demos, and marketing claims are not proof.

---

## 2. Locked release stages

### Release R0 — Safe test environment

**Objective:** Make an isolated test tenant and baseline the system without using client data.

**Scope:**
- Create a synthetic real-estate dataset with clearly marked test records.
- Add tenant/client/request correlation IDs to logs.
- Ensure test credentials and production credentials cannot mix.
- Keep MCP read-only and private/local during testing.
- Capture baseline health for agent manager, dashboard, memory, CRM, n8n, WhatsApp, and calendar.

**Gate:** No secret exposure, no cross-tenant reads, and all baseline health results recorded.

### Release R1 — Core real-estate truth

**Objective:** Make property and lead data authoritative and deterministic.

**Required entities:**
- `properties`: id, project, city, locality, type, BHK, area, price, availability, possession, source, verification timestamp.
- `leads`: id, consent, budget, location, BHK, property type, timeline, financing, stage, owner, source.
- `interactions`: channel, direction, message/event ID, timestamp, consent state, outcome.
- `appointments`: lead, property, slot, timezone, status, external event ID.
- `audit_events`: tenant, actor, agent, action, input hash, result, external ID, timestamp.

**Rules:** Unverified properties never enter customer recommendations. Pricing, availability, consent, and appointment state are structured facts, not LLM memory.

**Gate:** Fixture tests for create/read/update, duplicate prevention, verified-only matching, consent, and tenant isolation.

### Release R2 — Lead qualification and matching

**Objective:** Convert a raw lead into a safe, explainable sales opportunity.

**Workflow:**
```text
lead.created
→ normalize
→ consent check
→ required-field check
→ deterministic qualification score
→ verified property match
→ CRM stage update
→ next action
```

**Qualification fields:** budget, city/locality, BHK/type, timeline, financing, purpose, decision-maker status, consent.

**Gate:** At least 20 synthetic leads, including missing data, opt-out, duplicate, budget mismatch, no-match, and hot-lead cases. Expected result must be deterministic and explainable.

### Release R3 — CRM and communication tools

**Objective:** Connect real external tools only after their service health and credentials are verified.

**CRM:** real lead create/update/read, idempotency key, stage history, notes, owner assignment, API error handling.

**WhatsApp:** official API only; webhook verification, consent, approved templates, opt-out, delivery/read IDs, rate limits, retries, human handoff.

**Voice:** first support one-shot voice workflow; continuous duplex voice is a separate release requiring streaming audio, VAD, interruption, reconnect, and session persistence proof.

**Browser:** use only for explicitly approved workflows; persistent session, screenshot evidence, action audit, and no secret leakage.

**Gate:** Real sandbox or test account proves outbound delivery, inbound event, CRM record ID, idempotency, failure retry, and opt-out.

### Release R4 — Calendar and site visits

**Objective:** Make scheduling real and safe.

**Workflow:** availability → slot confirmation → external event creation → confirmation → reminder → reschedule/cancel → CRM update.

**Rules:** Dry-run adapters cannot be labelled production. Every booking needs a real external event ID and timezone. Duplicate bookings are blocked.

**Gate:** Book, reschedule, cancel, reminder, conflict, timeout, and recovery tests pass against a sandbox/test calendar.

### Release R5 — Proactive and autonomous operations

**Objective:** Turn reactive tools into controlled active workflows.

**Proactive jobs:**
- uncontacted-lead watcher
- overdue-follow-up watcher
- appointment reminder
- no-response reactivation
- stale-deal escalation
- integration health monitor

**Autonomous boundary:** The agent may plan and execute bounded steps, but pricing changes, consent decisions, customer messages outside approved policy, CRM deletion, and irreversible actions require deterministic rules or human approval.

**Required infrastructure:** durable queue, schedule persistence, retry/backoff, dead-letter handling, idempotency, heartbeat, alerting, pause/resume, audit trail.

**Gate:** Kill/restart worker during a test workflow; it must resume without duplicate message, duplicate booking, or lost state.

### Release R6 — Memory and brain

**Objective:** Provide useful, persistent, safe memory without making memory the source of business truth.

**Memory layers:**
1. Hot context: current conversation and active task.
2. Structured business memory: CRM/property/consent/appointment tables.
3. Episodic memory: verified events and outcomes.
4. Semantic memory: preferences, summaries, and reusable context.
5. Relationship memory: lead/property/client/agent relationships.
6. Session history: searchable conversation history with access controls.

**Memory contract:** Every record has tenant/client namespace, source, timestamp, retention/TTL policy, and safe deletion path. Secrets never enter memory.

**Local memory gate:** write, fresh-object read, restart/reopen recall, tenant isolation, TTL expiry/purge, scoped delete, and recovery must pass. Current local memory implementation has passed these smoke checks.

**GBrain gate:** Do not call it live until namespaced write, fresh-session query, restart/reopen recall, isolation, and health probe pass.

**Honcho gate:** Do not call it live until the server health endpoint, workspace/peer creation, relationship write/read, restart persistence, and tenant isolation pass.

**Brain design decision:** Use GBrain for semantic retrieval and Honcho for relationships only after verification. The authoritative facts remain structured business tables.

### Release R7 — Analytics and observability

**Objective:** Measure business outcomes and agent reliability.

**Required metrics:** lead response time, qualification rate, match rate, contact rate, site-visit rate, show-up rate, conversion rate, lost reason, source quality, tool error rate, retry rate, memory retrieval accuracy, cost/latency, and human escalations.

**Tracing:** Record agent-to-agent and tool spans with correlation IDs. Use a free/local OpenTelemetry-compatible approach where possible. Phoenix or another OSS evaluator may be evaluated only if license and operating cost remain acceptable.

**Gate:** Dashboard values are computed from real records, not hardcoded or demo data. A failed workflow is reproducible from its trace.

### Release R8 — Agency pilot

**Objective:** Prove one complete customer journey with controlled real/sandbox services.

**Minimum evidence:**
- 20 end-to-end lead scenarios.
- 10 verified property records.
- 5 correct qualification results.
- 5 correct property matches.
- 3 CRM writes with real record IDs.
- 3 official WhatsApp deliveries or sandbox equivalents.
- 2 calendar bookings.
- 1 reschedule and 1 cancellation.
- 1 opt-out test.
- 1 human handoff.
- 1 worker restart/recovery test.
- 0 tenant/data leaks.
- Complete audit logs.

**Gate:** A client-facing pilot is allowed only after all evidence is captured and reviewed.

### Release R9 — Client production

**Objective:** Operate as an agency service with support and rollback.

**Required:** per-client tenant, data import validation, onboarding checklist, service-level expectations, monitoring, backups, incident runbook, rollback, access review, retention/deletion process, human support channel, and monthly quality report.

**No-go conditions:** unverified property data, dry-run messaging, missing CRM audit, untested calendar writes, no opt-out handling, public unauthenticated MCP, or unknown tenant isolation.

---

## 3. Current verified position

- Agent manager: 34/34 healthy in the latest local health check.
- Named registry: 18 real-estate agents; runtime count and named registry must remain separate until reconciled.
- Foundation hardening: implemented and tested.
- Real-estate qualification/matching/follow-up domain logic: implemented and 7 focused tests pass.
- Read-only MCP bridge: implemented and 4 focused tests pass.
- Local persistent memory: restart, isolation, TTL, and scoped deletion smoke tests pass.
- GBrain: directory/source exists, live integration unverified.
- Honcho: directory/source exists, live integration unverified.
- CRM: live credentials/routes not verified.
- n8n/root webhook: unreachable from current host during previous verification.
- WhatsApp: dry-run/provider not configured.
- Calendar: dry-run/not configured.
- Continuous duplex voice: not demonstrated.

Current status is **production foundation / controlled pilot preparation**, not full autonomous agency production.

---

## 4. Extra capabilities required for a strong agency

1. Verified property ingestion and freshness checks.
2. Client-specific tenant and permission model.
3. Consent and opt-out enforcement across every channel.
4. Human-in-the-loop sales escalation.
5. Duplicate lead and duplicate booking prevention.
6. Tool outage fallback and retry policy.
7. Cost/latency budgets and model fallback.
8. Data retention, export, and deletion.
9. Prompt/tool versioning and regression evaluations.
10. Incident response and rollback.
11. Client onboarding and training documents.
12. Monthly agent quality and ROI report.
13. Competitor capability matrix based on evidence, not claims.

---

## 5. Execution order lock

Do not skip gates or jump directly to public/client deployment:

```text
R0 test tenant
→ R1 structured truth
→ R2 qualification/matching
→ R3 CRM/WhatsApp/voice/browser tools
→ R4 calendar/site visits
→ R5 proactive/autonomous workers
→ R6 GBrain/Honcho memory
→ R7 analytics/observability
→ R8 controlled pilot
→ R9 client production
```

Each release requires real test output and a written status: `WORKING`, `PARTIAL`, `FOUNDATION`, `UNVERIFIED`, or `MISSING`.

---

## 6. Free/OSS comparison note

The plan intentionally keeps the existing local/custom approach for low cost and control. Current OSS ecosystem research indicates that LangGraph is commonly used for stateful orchestration, Mastra offers integrated workflow/memory/observability, and Phoenix/Promptfoo are commonly used for tracing/evaluation/red-teaming. These tools may improve specific gaps, but they are not silently added: license, resource usage, migration cost, and actual test benefit must be compared before adoption.

**Decision:** Do not replace Hermes/QuickKitAI merely because a framework has more features. Add an OSS component only after a measured capability gap and a free/no-billing approval.

---

## Locked acceptance statement

QuickKitAI may be marketed as a **real-estate AI agency foundation / controlled pilot** before R8. It may be marketed as a **production autonomous real-estate workforce** only after R8 evidence passes and R9 operational controls are in place.
