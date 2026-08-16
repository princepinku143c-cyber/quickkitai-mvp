# QuickKitAI Multi-Agent Setup — OFFICIAL INTERNAL DOC

> Source of truth: live `delegate_task` behavior + `multi-agent-orchestration` skill.
> Ye external website nahi hai — ye system ke andar ka real documentation hai.

---

## 1. ARCHITECTURE — Kaise Kaam Karta Hai

```
                    ┌─────────────────────────┐
                    │   Telegram Gateway      │  ← tu yahan message karta hai
                    │   (swarm = main agent)  │
                    └───────────┬─────────────┘
                                │
                    ┌───────────▼─────────────┐
                    │   PARENT (Swarm)        │  ← main coordinator, tera order sunta hai
                    │   - chat padhta hai     │
                    │   - 2 agents spawn karta│
                    │   - partition set karta │
                    └───────────┬─────────────┘
                  ┌──────────────┼──────────────┐
                  │                             │
          ┌───────▼────────┐           ┌────────▼───────┐
          │  AGENT-1       │           │  AGENT-2       │
          │  (Dashboard    │           │  (Tera kaam)   │
          │   Auditor)     │           │                │
          │  frontend/src  │           │  backend/agents│
          │  READ + EDIT   │           │  /docs        │
          └────────────────┘           └────────────────┘
          Alag terminal.               Alag terminal.
          Alag context.                Alag context.
          Dono BACKGROUND mein parallel chalte hain.
```

---

## 2. PARTITION — Conflict Kaise Ruka?

Dono agents **same machine, same files** pe hain. Agar dono ne ek saath `dashboard_full.py` edit kiya → overwrite/conflict.

**Solution = FILE PARTITION (main set karta hoon):**

| Agent | Allowed Scope | Edit Karega |
|-------|--------------|-------------|
| **Agent-1** (Auditor) | `repo_golden/src/**` (frontend) | UI, CSS, React components, console fixes |
| **Agent-2** (Tera kaam) | `agents/**`, `*.md`, `dashboard_full.py` (backend) | jo tu bolega |

Matlab:
- Agent-1 sirf **frontend/src** chhuega
- Agent-2 sirf **backend/agents/docs** chhuega
- Dono kabhi same file pe nahi likhenge → **0 conflict**

Agar tu chaahe toh scope badal sakte hain (bolna part hai).

---

## 3. AGENTS AAPAS MEIN BAAT KAR SAKTE HAIN? — SHORT ANSWER: NAHI (by default)

`delegate_task` se bane agents **isolated leaf agents** hain:
- ❌ Ek-doosre ka chat nahi dekhte
- ❌ Direct message nahi bhej sakte
- ✅ Sirf **PARENT (main swarm)** unko coordinate karta hai

**Communication flow:**
```
Tu → Parent (swarm) → Agent-1 / Agent-2
Agent-1 result → Parent → Agent-2 (agar parent bole)
```
Matlab: agents aapas mein direct baat **nahi** karte, par **Parent unko sync kar deta hai**.
Agar Agent-1 ne dashboard fix kiya aur Agent-2 ko pata chalna chahiye → Parent bolega "Agent-2, ye change ho gaya, aage badh".

**Kanban option (advanced):** Agar tu chaahe full multi-profile setup (sales/marketing alag profiles), tab kanban board se agents task claim karte hain — par wo `delegate_task` leaf agents se alag system hai (heavy setup). Normal 2-agent kaam ke liye **Parent coordination hi enough hai**.

---

## 4. MID-SESSION MESSAGE — GALAT INTERPRET NAHI HOGA (CONFIRMED)

Jab tu beech mein message karega:
- System usko `[OUT-OF-BAND USER MESSAGE]` mark karta hai
- Ye **tool output nahi**, **injection nahi** — tera direct order hai
- Parent (main) use apni command samjhta hai
- Subagents isolated hain (chat nahi dekhte), par main unko redirect kar dunga

**Toh "interpret likh deta hai" wali tension GALAT hai.** Har beech-wala message = tera hi order.

---

## 5. CHAT COMMANDS (Simple)

| Tu bolega | Kya hoga |
|-----------|----------|
| `"do agent lagake dashboard refind kar aur doosra mera [KAAM] kare"` | Dono spawn + partition set |
| `"agent1: sidebar spacing fix kar"` | Agent-1 ko specific task |
| `"agent2: multi-account doc likh"` | Agent-2 ko specific task |
| `"donon agent rukwa de"` | Dono stop |
| `"status bata"` | Main dono ka progress bata dunga |

Complex command dene ki zarurat nahi.

---

## 6. 24×7 VS TIME-SLOT

- ❌ **24×7 background agents safely nahi** chala sakta (CPU/RAM full, conflict risk, kam control)
- ✅ **TIME-SLOT sahi hai**: "Agent-1 ko 2 ghante dashboard refine kar, phir report de"
- Main time-bound run karwaunga, phir output verify karke dunga

---

## 7. START KAISE KAREGA MAIN

1. Tu Agent-2 ka pehla kaam bata de
2. Main `delegate_task` se 2 agents spawn karunga (background, partitioned)
3. Har agent apna kaam karega, main monitor karunga
4. Done par consolidated report + screenshots + voice

---

## 8. CONFUSION CLEARER

| Confusion | Reality |
|-----------|---------|
| "Multiple agents setup mein partition hoga?" | ✅ HAAN — main file-scope partition set karta hoon |
| "Ek-doosre se baat kar sakte hain?" | ❌ Direct nahi, par Parent sync kar deta hai |
| "Official doc chahiye?" | ✅ Yehi hai (system ke andar, real) |
| "Website se padhna padega?" | ❌ Nahi, yehi internal doc enough hai |

---

**Next:** Agent-2 ko pehla kaam bata de, main spawn kar dunga.
