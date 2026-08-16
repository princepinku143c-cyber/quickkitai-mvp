# QuickKitAI — COMPLETE SYSTEM MAP (Single Source of Truth)

> Owner: Prince pinku | Updated: 2026-08-03 | All-in-one reference

---

## 🗺️ **BIG PICTURE MAP**

```
┌─────────────────────────────────────────────────────────────┐
│                      TELEGRAM GATEWAY                        │
│              (Hermes bot, allowlist-locked = YOUR ID)        │
│   ┌─────────────────────────────────────────────────────┐   │
│   │  CONTROL ROOM (this chat) — ONLY YOU have access    │   │
│   └─────────────────────────────────────────────────────┘   │
└───────────────────────────┬─────────────────────────────────┘
                            │  you command
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                 SWARM (Parent Coordinator)                   │
│   • Routes tasks, owns gateway, talks to you in Hinglish     │
│   • Spawns sub-agents via delegate_task                      │
│   • Consolidates all results → sends to YOUR chat            │
└───────────────────────────┬─────────────────────────────────┘
                            │  partition by file-scope
        ┌───────────────────┼───────────────────┐
        ▼                   ▼                   ▼
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│  AGENT-1     │    │  AGENT-2     │    │  AGENT-3     │
│  Frontend    │    │  Backend/    │    │  (more,      │
│  Refine      │    │  Docs/KAM    │    │  batched)    │
│  src/**      │    │  agents/**   │    │              │
└──────────────┘    └──────────────┘    └──────────────┘
   (max 3 parallel; 4-5+ → batches of 3)
        │                   │                   │
        └───────────────────┼───────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────────┐
│              QUICKKITAI PLATFORM (the product)               │
│  • 37 business agents live (sales, marketing, crm, youtube) │
│  • Agent Manager (port 8087) — start/stop/register          │
│  • Dashboard Frontend (React, 17 pages, :8803)              │
│  • Dashboard Backend (FastAPI, APIs, skills, CRM)           │
│  • Twenty CRM (real deals/contacts)                         │
│  • n8n (4 workflows)                                        │
│  • Postgres + Qdrant + Redis                                │
│  • Cloudflare tunnel → dashboard.quickkitai.com             │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                     CLIENT DELIVERY                         │
│  • Client gets OWN login (client_id scope) — own data only  │
│  • Client sees Dashboard + Reports, NOT your control room   │
│  • (Multi-account impl: +10 days from 2026-08-01)           │
└─────────────────────────────────────────────────────────────┘
```

---

## 📊 **AGENT INVENTORY (37 live)**

| Category | Agents |
|----------|--------|
| Core | sales, marketing, support, seo, research, ops, intel, geo, gsc, crm, crm_sync, lead_intake, onboarding, analytics, conversion, content, planning, security |
| Advanced | self_healing, advanced_memory, agent_memory, learning_system, planner, reporting, task, twenty_client, aeo, universal_sales |
| Custom (factory) | youtube, demo, linkedin_outreach (+ any you create) |

**19 Skills catalog** (auto-assigned via skill_auto_matcher): research, email_generation, lead_scoring, planning, memory, seo, content_generation, video_gen, social_media, outreach, crm_sync, and more.

---

## 🤖 **2-AGENT / MULTI-AGENT SETUP**

| Item | Detail |
|------|--------|
| How to start | You say: "do agent lagake dashboard refind kar + mera [KAAM] kar" |
| Spawn | `delegate_task` → background parallel leaf agents |
| Partition | Agent-1 = `repo_golden/src/**` (frontend). Agent-2 = `agents/**` + `*.md` (backend/docs) |
| Conflict | ZERO — separate files/folders, isolated terminals |
| Max parallel | **3 agents** (Hermes limit, not VPS-size) |
| 4-5+ agents | Batches of 3 (3 run → next 3) |
| 15-20 agents | 5-7 batches, ~10 min total — website claim (KVM8=10-15) is TRUE |
| Inter-agent talk | NO direct talk; PARENT (swarm) syncs them |
| Mid-session msg | OUT-OF-BAND = your order, never misinterpreted |
| Output | Consolidated in YOUR chat (report + screenshots + voice) |
| Client sees | Dashboard + reports only, NOT the agents |

### 3 vs 15 Agents (WhatsApp example)
- **3 agents:** 2 min, instant, small daily tasks
- **15 agents:** 5 batches (3×5), ~10 min, full campaign (youtube+links+sales+seo+insta+linkedin+twitter+email+research+support+onboarding+analytics+security+demo+planning)

---

## 🔒 **TELEGRAM ISOLATION (Control Room Lock)**

```
┌──────────────┐     allowlist     ┌──────────────────┐
│  YOUR ID     │ ─── only this ──▶ │  Bot accepts     │
│  (owner)     │                   │  YOUR messages   │
└──────────────┘                   └──────────────────┘
┌──────────────┐     blocked       ┌──────────────────┐
│ CLIENT/OTHER │ ─── not in list ─▶│  Bot ignores     │
│  anyone      │                   │  their messages  │
└──────────────┘                   └──────────────────┘
```

**Implementation:** Gateway config `TELEGRAM_ALLOWED_USERS = [your_telegram_id]`. Client gets separate bot/topic with own `client_id` scope. You = father, client = scoped user.

**Telegram Demo Flow (live):**
1. Bot token configured + allowlist = your ID
2. You msg: "agent lagao YouTube script ke liye"
3. Agent spawns background, works
4. You: "status bata" → bot: "70% done"
5. Done → bot: "script ready" + file + audio
6. Client handover → separate bot/topic, own dashboard

---

## 💰 **PRICING PLAN**

| Plan | VPS (client gives) | Our Price | Capacity | API keys |
|------|-------------------|-----------|----------|----------|
| **1: KVM 4** | Client's KVM 4 (4GB) | ₹49,999 (maint + key) | 5-6 agents + sub-agents | Client provides |
| **2: KVM 8** | Client's KVM 8 (8GB) | ₹89,999 (maint + key) | 10-15 agents + all sub-agents | We give ₹10k (5k LLM + 5k other); extra = client |

**Demo:** 30-min full demo to every client with their setup.

**Website:** quickkitai.com mentions all + USDT payment. UI changes only after your permission (lock UI first).

---

## 🧩 **SKILLS STATUS**

| Skill | Status | Note |
|-------|--------|------|
| karpathy-coding-guidelines | ✅ ACTIVE | I built it from github.com/multica-ai/andrej-karpathy-skills (198k⭐). Agents follow 4 principles → clean code |
| Google ADK | ❌ NOT installed | You saw it, not added. Manual integrate on request |
| Microsoft Agent Framework | ❌ NOT installed | Same as above |
| 129 Hermes skills | ✅ ACTIVE | Auto-load when task matches. No manual on/off needed |
| multi-agent-orchestration | ✅ ACTIVE | 2-3 agent spawn logic |

---

## ✅ **COMPLETED (12 items)**
Dashboard(17pg) • 37 agents • Agent Factory • Skills Page • 5-Round Test(65/65) • Visual Audit(0 errors) • 14 Enterprise Gaps • Onboarding+Consent • n8n(4 wf) • CRM(Twenty) • Multi-Agent Doc • Business Plan Notes • Karpathy Skill • tts 1.25x

## ⏳ **PENDING**
- [ ] **Telegram allowlist lock (your ID)** — DECIDED: WE WILL DO THIS. Lock control room so only your Telegram ID can command the bot; clients get separate bot/topic with own client_id scope. Ready, needs GO.
- [ ] YouTube video upload (your API key in Settings)
- [ ] Website pricing + USDT mention (after permission)
- [ ] Multi-account impl (+10 days)
- [ ] Google ADK / MS Agent integrate (if wanted)
- [ ] Audio cleanup: 10-day auto-delete policy for voice_*.ogg + audio_cache (decided: keep recent 10d, delete older; archive before delete)

---

*This is the single map. Update on every milestone.*
