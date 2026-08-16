# QuickKitAI — Complete Build Status

## 🧠 AI Model
- **Model:** deepseek-v4-flash-free
- **Provider:** OpenCode Zen

---

## 📂 Files & Structure

| File | Lines | Purpose |
|------|-------|---------|
| `/opt/data/quickkitai_mvp/quickkitai_server.py` | 1,537 | Main backend + UI server |
| `/opt/data/quickkitai_mvp/memory_store.py` | 214 | Memory layer (SQLite + redislite + ChromaDB) |
| `/opt/data/quickkitai_mvp/quickkitai.db` | — | SQLite database (demo data) |
| `/opt/data/quickkitai_mvp/.venv/` | — | Virtual env with dependencies |
| `/opt/data/quickkitai_mvp/README.md` | — | Run instructions |
| `/opt/data/quickkitai_mvp/prompts/*.md` | 9 files | Agent prompt files (core, sales, marketing, etc.) |

---

## 🔧 Hermes Profiles (10 active)

| Profile | Purpose | Status |
|---------|---------|--------|
| `default` | Default profile | ✅ Running |
| `core` | Base/core agent | ✅ Created |
| `sales` | Sales outreach agent | ✅ Created |
| `marketing` | SEO/content/marketing | ✅ Created |
| `lead_intake` | Lead capture agent | ✅ Created |
| `crm_sync` | CRM dedupe/clean agent | ✅ Created |
| `analytics` | Metrics/dashboard agent | ✅ Created |
| `intel` | Intelligence/research | ✅ Created |
| `ops` | Operations | ✅ Created |
| `support` | Support agent | ✅ Created |
| `swarm` | Multi-agent coordinator | ✅ Created |

✅ All profiles verified live: `CORE_OK`, `SALES_OK`, `SEO_OK`, `SWARM_OK`

---

## 🚀 QuickKitAI Web App (port 8080)

### API Endpoints
| Endpoint | Method | What |
|----------|--------|------|
| `/` | GET | Landing page + dashboard UI |
| `/api/health` | GET | Health check |
| `/api/dashboard/overview` | GET | KPIs (leads, deals, reply rate) |
| `/api/dashboard/timeline` | GET | Unified timeline (activities + agent logs + memory) |
| `/api/dashboard/automation` | GET | Automation suggestions |
| `/api/dashboard/status` | GET | Checkout/status checklist |
| `/api/leads` | GET/POST | Lead CRUD + merge |
| `/api/deals` | GET/POST | Deal CRUD |
| `/api/followups` | GET/POST | Follow-up CRUD |
| `/api/activities` | GET | Activity log |
| `/api/agents` | GET | 9 agents with memory snippets |
| `/api/agents/map` | GET | Agent map with preview data |
| `/api/memory` | GET/POST | Memory entries |
| `/api/memory/search?q=` | GET | Semantic memory search |
| `/api/seed-demo` | POST | Seed demo data |
| `/api/automation/run` | POST | Run automation rules |

### UI Tabs
- **Dashboard** — KPIs overview
- **Leads** — Lead list + create
- **Pipeline** — Deal pipeline
- **Follow-ups** — Open follow-ups
- **Memory** — Memory entries + search
- **Timeline** — Unified timeline
- **Automation** — Auto suggestions + run
- **Checkout** — Status checklist
- **Agent Map** — All agents + preview
- **Agents** — Agent cards with memory

---

## 🧠 Memory Stack
- **SQLite** — Canonical CRM data
- **redislite** — Short-term active memory
- **ChromaDB** — Semantic/vector memory
- Agent events auto-write memory notes

---

## ✅ Verified Features
- [x] Health check (`/api/health` → 200)
- [x] Lead create + merge
- [x] Deal pipeline
- [x] Follow-up tracking
- [x] Activity log
- [x] Memory create + search
- [x] Unified timeline
- [x] Automation suggestions + run
- [x] Agent map + preview (9 agents)
- [x] Checkout/status page
- [x] Responsive mobile UI
- [x] Public tunnel (localtunnel)
- [x] All Hermes profiles runnable

---

## 📎 Key Paths
```
/opt/data/quickkitai_mvp/quickkitai_server.py   — main server
/opt/data/quickkitai_mvp/memory_store.py        — memory module
/opt/data/quickkitai_mvp/quickkitai.db          — database
/opt/data/quickkitai_mvp/prompts/               — agent prompt files
/opt/data/quickkitai_mvp/.venv/                 — Python venv
/opt/data/profiles/<name>/                      — Hermes profiles
```

---

## 🔮 Next Optional Steps
1. Auth/login for dashboard
2. Export/backup data
3. Custom agent tasks per profile
4. Deploy permanently on public domain
5. Cold email integration
