# QuickKitAI - COMPLETE SYSTEM STATUS & CONTEXT
# Generated: 2026-07-27 | Owner: Prince Pinku (QuickKitAI Founder)
# This doc = permanent record of all completed work + system state

## USER PROFILE
- Name: Prince Pinku
- Company: QuickKitAI (founder)
- Language: Hinglish Roman only (NO Devanagari)
- Style: ONE-SHOT delivery (no command spread)
- Prefers: Webhook exec (172.17.0.1:9001) over manual VPS commands
- Voice: Groq STT + Edge TTS (hi-IN-MadhurNeural)

## COMPLETED WORK (all DONE)
[1] Voice STT fixed - Groq provider, GROQ_API_KEY set
[2] Voice TTS fixed - Edge Hindi MadhurNeural (replaced robotic OpenAI)
[3] SEO Rank Tracker - daily cron 0f747abc8c82 (6AM), writes rankings.json
[4] Stability Watchdog - cron 674c4190b27e (every 2h)
[5] Auto-Heal - host cron */3 * * * * (watchdog/autoheal.sh)
[6] CRM Real Data - Prince Pinku + QuickKitAI + 3 Agents (Sales/Marketing/Support)
[7] Dashboard 8800 - syntax error fixed, LIVE, shows health+SEO+restart
[8] Context Bridge skill - quickkitai-context-bridge (auto-loads KEY FACTS)
[9] Session persistence - sessions.enabled=true, persistence=json
[10] Permanent Backup - state_backup.sh every 6h (0 */6 * * *)

## SYSTEM STATE (healthy)
- Docker: n8n, twenty, qdrant, postgres, redis = all UP healthy
- Traefik: crm.quickkitai.com SSL active
- Dashboard: http://200.97.174.111:8800 (LIVE)
- CRM: https://crm.quickkitai.com (login: alonebubby@gmail.com / 963963963)
- Hermes: v0.19.0, model opencode/deepseek-v4-flash-free

## NOUS SUBSCRIPTION (all active)
- Browser automation: browser-use (use_gateway=true)
- Image gen: FAL (use_gateway=true)
- Web: Firecrawl (use_gateway=true)
- STT: Groq
- TTS: Edge Hindi

## PERMANENT BACKUP LOCATION
/opt/data/quickkitai_mvp/state_backups/state_*.json (every 6h)
Memory: MEMORY.md + USER.md (always injected)

## KNOWN ISSUES
- session_search returns empty (conversation DB not persisting on host yet)
  -> Mitigation: Context Bridge skill + MEMORY.md/USER.md = reliable source
- Model switches reset tone but NOT memory (always re-state context)

## HOW TO RECOVER CONTEXT (if agent "forgets")
1. Load skill: quickkitai-context-bridge
2. Read MEMORY.md + USER.md
3. Run session_search (may be empty - use this doc instead)
4. State one-line confirmation to user

