# Memory Powers: Tonbi Stack vs QuickKitAI Stack (A to Z)

**Research Date:** 2026-08-06
**Sources:** GitHub (elkimek/hermes-gbrain-honcho), Vectorize, Reddit r/hermesagent, YouTube @tonbisaigarage

---

## 🅰️ A TO Z COMPARISON

### A. Architecture (Memory Layers)
| Layer | Tonbi Stack | QuickKitAI (Humara) |
|---|---|---|
| Hot tier | MEMORY.md + USER.md (injected every turn) | ✅ Same (Hermes native) |
| Relationship | Honcho (person/relationship memory) | ❌ Missing |
| Corpus | GBrain (markdown + Postgres + pgvector) | ⚠️ client_vaults JSON (lightweight) |
| Warm tier | Obsidian vault (daily notes, reference) | ❌ Missing |
| Search | FTS5 session search + vector hybrid | ✅ FTS5 session search (Hermes native) |

### B. Boundary / Limits
- **Tonbi:** Hermes bounded memory (~3600 chars, forces curation) + GBrain unlimited corpus
- **Humara:** Hermes bounded memory (✅) + client_vaults (unlimited but manual)

### C. Curation Philosophy
- **Tonbi:** "Bounded memory forces curation" — small, always-active
- **Humara:** Same Hermes philosophy (✅ inherited)

### D. Database Backend
- **Tonbi:** Postgres + pgvector + hybrid search (GBrain)
- **Humara:** JSON files (no DB) — simpler, free, but no semantic search

### E. Entity Graph
- **Tonbi:** GBrain typed links across graph (who works at X, what Bob invested)
- **Humara:** ❌ No graph

### F. Failure Recovery
- **Tonbi:** Git-versioned brain repo (rollback)
- **Humara:** ✅ Memory.md backup exists, client_vaults manual

### G. GBrain Native
- **Tonbi:** ✅ Installed (25K+ stars, MIT)
- **Humara:** ❌ JSON alt (demo_client.json)

### H. Honcho (Roles)
- **Tonbi:** ✅ Agent role boundaries
- **Humara:** ❌ Missing

### I. Installation Effort
- **Tonbi:** GBrain + Honcho + Obsidian (3 installs)
- **Humara:** client_vaults (0 installs, already there)

### J. JSON vs Markdown
- **Tonbi:** Markdown source-of-truth (GBrain)
- **Humara:** JSON (client_vaults)

### K. Knowledge Base (Wiki)
- **Tonbi:** LLM Wiki (Karpathy) - files-first
- **Humara:** ❌ No wiki (skills act as mini-KB)

### L. Learning Loop
- **Tonbi:** Memory review agent every 10 turns → USER.md
- **Humara:** ✅ Same (Hermes native session learning)

### M. Multi-Agent Memory
- **Tonbi:** Kanban agents share GBrain
- **Humara:** ✅ 34 agents, shared MEMORY.md (hot tier)

### N. No-Billing Constraint
- **Tonbi:** Postgres needs hosting ($)
- **Humara:** ✅ JSON free, no hosting

### O. Obsidian Integration
- **Tonbi:** ✅ Vault as warm tier
- **Humara:** ❌ Missing

### P. Persistence Across Sessions
- Both: ✅ (Hermes session_search)

### Q. Query Latency
- **Tonbi:** Vector search (fast but needs infra)
- **Humara:** File read (instant, no infra)

### R. Relationship Memory
- **Tonbi:** Honcho (knows YOU)
- **Humara:** ❌ Only USER.md (static)

### S. Scalability
- **Tonbi:** Thousands of files (GBrain)
- **Humara:** Limited by JSON manual mgmt

### T. Token Cost
- **Tonbi:** GBrain retrieval adds tokens
- **Humara:** ✅ Lower (bounded memory only)

### U. User Model Depth
- **Tonbi:** Honcho + USER.md (deep)
- **Humara:** USER.md only (shallow)

### V. Vector Embeddings
- **Tonbi:** ✅ pgvector
- **Humara:** ❌ None

### W. Warm/Cold Tiers
- **Tonbi:** 3 tiers (hot/warm/cold)
- **Humara:** 1 tier (hot only)

### X. XML/Markdown Skills
- Both: ✅ Skills system

### Y. YouTube/External Learning
- **Tonbi:** GBrain ingests外部 data
- **Humara:** ❌ Manual only

### Z. Zero-Config
- **Tonbi:** Needs setup
- **Humara:** ✅ Works out-of-box (Hermes native)

---

## 🏆 VERDICT: Kaunsa Powerful?

| Aspect | Winner | Why |
|---|---|---|
| Semantic search | **Tonbi** | pgvector + hybrid |
| Relationship memory | **Tonbi** | Honcho |
| Cost (free) | **Humara** | No DB hosting |
| Latency | **Humara** | File read |
| Setup effort | **Humara** | 0 installs |
| Scalability | **Tonbi** | Thousands of files |
| Bounded curation | **Tie** | Both Hermes native |
| Multi-agent | **Tie** | Both share memory |

**Conclusion:** Tonbi ka stack **technically zyada powerful** hai (semantic + relationship + scale). Par humara **practical + free + instant** hai. 

**Best of both:** Humara + Honcho + Obsidian add karo = Tonbi ke barabar, par free (JSON/Markdown, no Postgres).

---

## 📋 Humara Current Memory (Jo Install Hua):
1. MEMORY.md (32 sections, hot tier) ✅
2. USER.md (preferences) ✅
3. client_vaults/demo_client.json (GBrain alt) ⚠️
4. skills/quickkitai-agency-toolkit ✅
5. session_search (FTS5) ✅
6. VPS Chrome CDP (locked) ✅

**Missing for full parity:** Honcho, Obsidian, pgvector
