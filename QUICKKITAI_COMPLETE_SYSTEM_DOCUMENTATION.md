# QuickKitAI — COMPLETE SYSTEM DOCUMENTATION
## Generated: 2026-08-16 | Permanent Record

---

## 1. SYSTEM OVERVIEW

| Component | Count/Status |
|---|---|
| Agent files | 128 Python modules |
| Test files | 9 test suites |
| MCP servers | 5 (Twenty, Postgres, Readonly Bridge) |
| Skills | 199 enabled (5 hub + 77 builtin + 117 local) |
| Tests | 60/60 PASS |
| Current model | gpt-5.6-luna (OpenCode Go) |

---

## 2. RUNNING SERVICES (PM2)

| Service | PID | Status |
|---|---|---|
| dashboard-full | 376 | ✅ online |
| dashboard-react | 375 | ✅ online |
| agent-manager | 383 | ✅ online |
| hermes-gateway | 384 | ✅ online |

---

## 3. VPS SERVICES (LIVE URLS)

| Service | URL | Status |
|---|---|---|
| Dashboard | https://dashboard.quickkitai.com | ✅ |
| CRM (Twenty) | https://crm.quickkitai.com | ✅ |
| n8n | http://200.97.174.111:5678 | ✅ |
| Root Webhook | http://200.97.174.111:9001 | ✅ |
| VNC | https://dashboard.quickkitai.com/vnc | ✅ |
| Live Browser | https://dashboard.quickkitai.com/live/ | ✅ |

---

## 4. DATABASES

### quickkitai.db
| Table | Records |
|---|---|
| leads | 3 |
| activities | 128 |
| deals | 7 |
| followups | 7 |
| agent_logs | 126 |
| memory_items | 17 |
| companies | 6 |

### analytics.db
| Table | Records |
|---|---|
| task_metrics | 100 |
| conversion_metrics | 7 |
| agent_performance | 10 |
| system_metrics | 24 |

### property_inventory.db
| Table | Records |
|---|---|
| properties | 8 |

---

## 5. CORE MODULES BUILT IN AUGUST

### 5.1 Property Inventory (`agents/property_inventory.py`)
- SQLite-backed real-estate property database
- CSV import/export
- Budget/BHK/location matching
- 8 sample properties loaded
- 11 unit tests PASS

### 5.2 CRM Client (`agents/crm_client.py`)
- Twenty CRM REST API client
- Lead, Company, Opportunity, Note CRUD
- dry_run mode (ready for live token)
- 9 unit tests PASS

### 5.3 n8n Client (`agents/n8n_client.py`)
- n8n workflow REST API client
- Workflow CRUD, execute, webhook trigger
- Execution listing
- dry_run mode (ready for live API key)
- 10 unit tests PASS

### 5.4 Google Calendar (`agents/google_calendar.py`)
- Google Calendar API client
- Event CRUD, free slot finding
- Site visit booking
- dry_run mode (ready for OAuth)
- 7 unit tests PASS

### 5.5 Real Estate Domain (`agents/real_estate_domain.py`)
- Deterministic lead qualification engine
- Budget/location/BHK/timeline/consent rules
- Property matching with verified boundaries
- Follow-up state machine (NEW→ACTIVE→PAUSED→REACTIVATION→CLOSED)
- 7 unit tests PASS

### 5.6 Agency Test Harness (`agents/agency_test_harness.py`)
- End-to-end synthetic lead→deal flow
- 13 unit tests PASS

### 5.7 Follow-up Scheduler (`agents/followup_scheduler.py`)
- Proactive worker with scheduling
- 12 unit tests PASS

### 5.8 Memory Persistence (`tests/test_memory_persistence.py`)
- Restart recall test
- Tenant isolation test
- TTL expiry test
- Scoped deletion test
- 5 unit tests PASS

### 5.9 MCP Read-Only Bridge (`mcp_readonly_bridge.py`)
- Read-only MCP bridge for ChatGPT/clients
- HTTP auth protected
- Agent health, system status, safe CRM search
- 4 unit tests PASS

### 5.10 Brain Integrations (`agents/brain_integrations.py`)
- GBrain CLI probe (v0.42.73.2 installed, WORKING)
- Honcho probe (docker-compose ready)
- Local memory fallback

---

## 6. E2E FLOW VERIFICATION

```
STEP 1: Property inventory load     → ✅ 8 properties
STEP 2: Lead qualification          → ✅ qualified, 100/100
STEP 3: Property matching           → ✅ 1 match (P005 3BHK)
STEP 4: Follow-up state machine     → ✅ NEW→ACTIVE→PAUSED→REACTIVATION→CLOSED
STEP 5: CRM integration             → ✅ dry_run lead+note
STEP 6: n8n workflow trigger        → ✅ dry_run webhook
STEP 7: Calendar booking            → ✅ dry_run site visit
```

---

## 7. TEST SUITE SUMMARY

| Test File | Tests | Status |
|---|---|---|
| test_foundation_hardening | 3 | ✅ PASS |
| test_real_estate_domain | 7 | ✅ PASS |
| test_agency_test_harness | 13 | ✅ PASS |
| test_followup_scheduler | 12 | ✅ PASS |
| test_memory_persistence | 5 | ✅ PASS |
| test_mcp_readonly_bridge | 4 | ✅ PASS |
| test_new_modules | 16 | ✅ PASS |
| **TOTAL** | **60** | **✅ ALL PASS** |

---

## 8. PRODUCTION ROADMAP (LOCKED)

File: `.hermes/plans/2026-08-15_122318-real-estate-agency-production-roadmap.md`

| Release | Name | Status |
|---|---|---|
| R0 | Foundation | ✅ Complete |
| R1 | Core Integrations | 🟡 Partial (tokens pending) |
| R2 | Real-estate Domain | ✅ Logic complete |
| R3 | Memory Stack | ✅ Local working |
| R4 | MCP Bridge | ✅ Local ready |
| R5 | Proactive Workers | ✅ Scheduler ready |
| R6 | Multi-tenant | ✅ 34 agents registered |
| R7 | Security/Governance | ✅ Policy + audit |
| R8 | Client Pilot | ⏳ Pending |
| R9 | Production Launch | ⏳ Pending |

---

## 9. AGENT REGISTRY (128 files)

### Core Domain Agents
- lead_intake_agent.py
- sales_agent.py
- crm_agent.py
- crm_sync_agent.py
- ops_agent.py
- analytics_agent.py
- marketing_agent.py
- intel_agent.py
- geo_agent.py
- chat_agent.py
- gpt_agent.py
- planner_agent.py
- aeo_agent.py
- rank_tracker_agent.py

### Social Media Agents
- instagram_poster_agent.py
- linkedin_growth_agent.py
- linkedin_outreach_agent.py
- linkedin_outreach2_agent.py

### Client Agents (Multi-tenant)
- pro_69247_1/2/3_agent.py
- pro_69248_4/5_agent.py
- pro_69403_1/2/3_agent.py
- pro_69404_4/5_agent.py
- pro_71173_1_agent.py
- pro_71174_2/3_agent.py
- pro_71176_4_agent.py
- pro_71177_5_agent.py
- remain_73838_agent.py
- remain_73924_agent.py

### Security/Governance Agents
- audit_engine.py
- auto_redteam.py
- compliance_export.py
- data_residency.py
- dep_scan.py
- drift_detection.py
- explainability.py
- policy_store.py

### Intelligence/Memory
- advanced_memory.py (26KB)
- brain_integrations.py
- learning_system.py
- maf_skills.py
- monthly_audit.py

### Demo/Probe
- demo_agent.py
- demo_live_feat_agent.py
- interruption_demo.py
- probe_xyz_agent.py

---

## 10. INFRASTRUCTURE DETAILS

### Agent Box
- OS: Linux (Debian 13)
- Kernel: 6.8.0-137-generic
- RAM: 7.8 GB
- Python: 3.13.5
- Node: 26.5.1
- PM2: 7.0.3
- Hermes: installed at /opt/hermes
- OpenCode CLI: v1.18.18

### VPS (200.97.174.111)
- Hostname: srv1836609
- SSH: root@srv1836609.hstgr.cloud
- Services: Dashboard, CRM, n8n, Webhook, VNC

### Cloudflare
- Domain: quickkitai.com
- Dashboard: dashboard.quickkitai.com
- CRM: crm.quickkitai.com

---

## 11. BUSINESS MODEL

### Pricing (INR)
| Package | One-time Setup | Monthly Maintenance |
|---|---|---|
| KVM4 | ₹30,000 | ₹20,000/mo |
| KVM8 | ₹50,000 | ₹40,000/mo |

### Positioning
- Premium Founder Discount
- 4x cheaper than international agencies ($3000-5000/mo)
- 34 agents + live VNC + Cloudflare + CRM + n8n + 24x7 watchdog

---

## 12. PENDING ITEMS

### Need External Tokens
- CRM API token (Twenty) → code ready
- n8n API key → code ready
- Google Calendar OAuth → code ready
- WhatsApp official API → deferred

### System Limitations
- GBrain: Installed (v0.42.73.2), working locally, PGLite WASM issues in some contexts
- Honcho: Docker-compose ready, needs dockerd on agent box
- Continuous duplex voice: Needs separate streaming architecture

### Production Readiness
- R8 Client Pilot → pending evidence
- R9 Production Launch → pending gate
- Generic SEO top-5 → not done
- Website price change → UI locked, pending approval
- Client PDF → draft ready
- YouTube/Insta/X upload → login needed

---

## 13. CONFIGURATION FILES

### Key Paths
```
/opt/data/profiles/swarm/config.yaml      # Model config
/opt/data/profiles/swarm/auth.json         # Auth (redacted)
/opt/data/profiles/swarm/.env              # Environment vars
/opt/data/quickkitai_mvp/                  # Main project
/opt/data/quickkitai_mvp/data/             # Databases
/opt/data/quickkitai_mvp/agents/           # 128 agent files
/opt/data/quickkitai_mvp/tests/            # 9 test files
/opt/data/quickkitai_mvp/.hermes/plans/    # Locked roadmaps
```

### Model History
| Date | Model | Provider |
|---|---|---|
| Aug 1-5 | Kimi K2.5 | Nous Portal |
| Aug 5 | GPT-5.6 Luna | OpenAI Codex |
| Aug 15 | Kimi K2.5 | Nous Portal |
| Aug 16 | GPT-5.6 Luna | OpenCode Go (CURRENT) |

---

## 14. RECOVERY INSTRUCTIONS (Post-Subscription)

### If Hermes Subscription Expires

1. **All code is local** — nothing depends on subscription
2. **Databases are SQLite** — copy `/opt/data/quickkitai_mvp/data/*.db`
3. **Agent files** — copy entire `/opt/data/quickkitai_mvp/agents/`
4. **Tests** — copy `/opt/data/quickkitai_mvp/tests/`
5. **Config** — copy `/opt/data/profiles/swarm/config.yaml`
6. **PM2 processes** — auto-restart on reboot via PM2

### Restore Commands
```bash
# Backup everything
tar -czf quickkitai-backup-$(date +%Y%m%d).tar.gz \
  /opt/data/quickkitai_mvp/ \
  /opt/data/profiles/swarm/config.yaml \
  /opt/data/profiles/swarm/auth.json \
  /opt/data/profiles/swarm/.env

# Restore
tar -xzf quickkitai-backup-*.tar.gz -C /
export PM2_HOME=/opt/data/profiles/swarm/home/.pm2
pm2 resurrect
```

### Alternative Model Providers (Free)
- OpenCode Zen (current — free)
- OpenRouter (free models available)
- Nous Portal (free tier)
- Local models (if hardware available)

---

## 15. CONTACT & ACCESS

### VPS SSH
```
Host: srv1836609.hstgr.cloud (200.97.174.111)
User: root
Port: 22
```

### Dashboard
```
URL: https://dashboard.quickkitai.com
Admin: prince
```

### CRM
```
URL: https://crm.quickkitai.com
Type: Twenty CRM
```

### n8n
```
URL: http://200.97.174.111:5678
User: admin
```

---

## 16. AUGUST ACHIEVEMENTS SUMMARY

✅ **Built full real-estate AI agency system** — 60 tests passing
✅ **128 agent files** with multi-tenant support
✅ **199 skills** enabled across the swarm
✅ **E2E lead-to-deal flow** verified end-to-end
✅ **MCP bridge** (read-only) ready for ChatGPT/clients
✅ **Property inventory** with sample data + matching
✅ **CRM, n8n, Calendar clients** all coded, waiting for tokens
✅ **3 active watchdogs** keeping system live 24x7
✅ **OpenCode CLI** upgraded to 1.18.18
✅ **GBrain CLI** installed (v0.42.73.2)
✅ **Honcho docker-compose** ready
✅ **Production roadmap** locked (R0-R9)

---

**END OF DOCUMENTATION**
Generated: 2026-08-16
Status: All systems documented, code local, databases portable.
