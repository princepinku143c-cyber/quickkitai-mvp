# QuickKitAI Live Context Journal
# Rolling incremental log - captures conversation/decisions since last full backup
# This is the CONTINUITY file: on model switch, Context Bridge loads this so nothing is lost.

## 2026-07-27 — Session (Swarm Coordinator)
**User:** Prince Pinku, QuickKitAI founder. Hinglish Roman only, NO Devanagari.
**Style:** ONE-SHOT delivery. Frustration = "bar bar comand mat chala" → consolidate all into one command.

### Completed Work (all DONE):
- [1] Voice STT = Groq (GROQ_API_KEY set, stt.provider=groq)
- [2] Voice TTS = Edge Hindi (hi-IN-MadhurNeural) — replaced robotic OpenAI
- [3] SEO Rank Tracker: daily cron 0f747abc8c82 (6AM) → rankings.json
- [4] Stability Watchdog: cron 674c4190b27e (every 2h)
- [5] Auto-Heal: host cron */3 * * * * (watchdog/autoheal.sh)
- [6] CRM Real Data: Prince Pinku + QuickKitAI + 3 Agents (Sales/Marketing/Support)
- [7] Dashboard 8800: syntax fixed, LIVE (health+SEO+restart)
- [8] Context Bridge skill: quickkitai-context-bridge (auto-loads KEY FACTS)
- [9] Session persistence: sessions.enabled=true, persistence=json
- [10] State Backup: state_backup.sh every 6h → state_backups/state_*.json

### System State (healthy):
- Docker: n8n, twenty, qdrant, postgres, redis = UP healthy
- Traefik: crm.quickkitai.com SSL active
- Dashboard: http://200.97.174.111:8800 LIVE
- CRM: https://crm.quickkitai.com (alonebubby@gmail.com / 963963963)
- Hermes: v0.19.0, model opencode/deepseek-v4-flash-free

### User Concern & Fix:
- Model switch → "forgetting" (new session, tone resets)
- FIX: Context Bridge + journal + pre-switch backup = seamless continue

### Nous Subscription (full active):
- Browser-use, FAL image_gen, Firecrawl web, Groq STT, Edge TTS

---
<!-- NEW ENTRIES APPENDED BELOW THIS LINE -->

## PRE-SWITCH SNAPSHOT [20260727_031928] — test-run
- Auto-captured before model switch
- State: /opt/data/quickkitai_mvp/state_backups/pre_switch_20260727_031928.json
- All conversations + decisions preserved in this journal
- Memory: MEMORY.md + USER.md intact

---

## 🔴 HARD RULE (added 2026-07-27 after user frustration)
**If unsure/forgot something → ASK user before proceeding.**
- Never guess. Never proceed blind. Never mix up facts.
- User: "jab bhulta hai mere ko pooch ke bhulna chahiye"
- No bakchodi. Confirm context first, then act.
- When in doubt, clarify — don't assume.

## USER VERIFIED MEMORY IS INTACT (2026-07-27)
User tested "kya yaad hai" — agent showed full memory (12 items).
All work preserved. Nothing lost. Data NOT wasted.


---

## 🔐 CREDENTIAL STRICT RULE (added 2026-07-27)
- Any credential user provides MUST be saved to `/opt/data/quickkitai_mvp/data/security/api_keys.json` IMMEDIATELY (never rely on chat memory alone).
- On every session start: load CREDENTIAL_INVENTORY.md + confirm with user whats stored.
- If user references a credential that is MISSING from storage → ASK user, do NOT guess or proceed blind.
- Current stored: Cloudflare only. MISSING: GitHub, Vercel (user said gave but not in storage).
- See CREDENTIAL_INVENTORY.md for full double-check.

