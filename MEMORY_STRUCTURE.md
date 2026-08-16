# QuickKitAI MEMORY STRUCTURE - How The Agent Remembers
# Generated: 2026-07-27 | Owner: Prince Pinku
# This doc explains the LAYERS of memory so nothing is ever lost again.

## LAYER 1: MEMORY.md + USER.md (Hermes native, auto-injected every turn)
- Location: /opt/data/profiles/swarm/memories/
- What: User identity, preferences, hard rules, key system facts
- Loaded: AUTOMATICALLY by Hermes at the start of EVERY message
- Reset-safe: YES (files on host disk)
- Limitation: 2200 char cap each - must be concise

## LAYER 2: context_journal.md (Rolling continuity log)
- Location: /opt/data/quickkitai_mvp/context_journal.md
- What: All conversations, decisions, completed work, HARD RULES
- Loaded: By Context Bridge skill at session start
- Reset-safe: YES (host disk)
- Purpose: Model-switch continuity - new model reads this, continues seamlessly

## LAYER 3: CREDENTIAL_INVENTORY.md + vault/
- Location: /opt/data/quickkitai_mvp/CREDENTIAL_INVENTORY.md
-           /opt/data/quickkitai_mvp/vault/credentials.enc (+ .json mirror)
- What: All platform tokens (Cloudflare stored, GitHub/Vercel PENDING)
- Loaded: By Context Bridge skill at session start
- Reset-safe: YES (host disk, encrypted)
- Access: python3 vault/vault.py (masks values)

## LAYER 4: state_backups/ (Every 6h full snapshot)
- Location: /opt/data/quickkitai_mvp/state_backups/state_*.json
- What: Full system state dump (containers, model, voice, etc)
- Triggered: Host cron 0 */6 * * *
- Reset-safe: YES

## LAYER 5: model_switch_backup.sh (Pre-switch capture)
- Location: /opt/data/quickkitai_mvp/model_switch_backup.sh
- What: Runs BEFORE model switch - saves journal+state+memory to backups
- Purpose: Even if reset happens, pre-switch snapshot is safe

## LAYER 6: SYSTEM_STATUS.md + CREDENTIAL_INVENTORY.md (Human-readable)
- Location: /opt/data/quickkitai_mvp/
- What: Plain-English summary of all completed work + credentials

## WHY "FORGETTING" HAPPENED BEFORE:
- Conversation chat DB not persisting on host (session_search empty)
- Credentials given in chat but NOT saved to vault file
- Model switch = new session = tone reset (but memory files survive)

## THE FIX (strict rules now active):
1. Any credential user gives -> IMMEDIATELY save to vault/ (never chat-only)
2. Every session start -> Context Bridge loads journal + vault + memory
3. If credential referenced but missing -> ASK user, never guess
4. Model switch -> pre-switch backup auto-runs
5. All files on HOST disk = survive container/Hermes restart

## HOW TO RECOVER IF AGENT "FORGETS":
1. Say "context bridge load" or just start task
2. Agent reads MEMORY.md + journal + vault automatically
3. If still gaps, agent ASKS (per hard rule) instead of guessing
4. Full history in context_journal.md + state_backups/

## VERIFY (double-check command):
python3 /opt/data/quickkitai_mvp/vault/vault.py   # shows all stored creds (masked)
cat /opt/data/quickkitai_mvp/CREDENTIAL_INVENTORY.md  # whats stored/missing

