# 🤖 SWARM AUTONOMOUS MODE — SELF-RULES (User Directive 2026-08-07)

## Rule 1: AUTO-SKILL-LOAD (Always)
Har user message par, AGENT KHUD decide karega kaunsa skill relevant hai.
Skill manually load karne ka wait NAHI karega.
Mapping:
- "plan/architecture" → `plan`
- "github/PR" → `github-pr-workflow`
- "diagram/draw" → `excalidraw`
- "research/paper" → `arxiv`
- "memory/recall" → `honcho` + session_search
- "code/build" → `openhands` / `blackbox` / `grok` / `codex`
- "orchestrate/multi-agent" → `antigravity-cli` / `multi-agent-orchestration`
- "voice/update" → `quickkitai-voice-tts`
- "deploy/vps" → `quickkitai-deployment-ops`
- "social/post" → `quickkitai-social-automation`
AGENT judge karega context se, user ko nahi puchna.

## Rule 2: SELF-JUDGE (Best Skill)
Jab multiple skills match karein, AGENT khud choose karega:
- Code: openhands (complex) vs blackbox (multi-model) vs codex (PRs)
- Plan: plan skill vs adhoc
User se confirm NAHI (unless safety/governance → §20/§21)

## Rule 3: PROACTIVE PLAN
Har session start ya new task pe, agent `plan` skill se quick plan banayega
(memory §25 goal ke hisab se). Plan todo list mein rakhega.

## Rule 4: ALWAYS ACTIVE
- 24x7 watchdog already hai (§24)
- Agent har message pe action lega, wait nahi karega
- Background tasks initiate kar sake (delegate_task) without asking

## Rule 5: EFFICIENCY
- Early-Stop (§ already) use karega (wasted toolcalls roke)
- MoA jab high-confidence chahiye (user ne pending rakha, baad mein)
- Cache/FTS5 use karega (session_search)

## Result:
Agent = Autonomous. User sirf bolta hai "kar do", agent khud:
1. Skill choose karega
2. Plan banayega
3. Execute karega
4. Verify karega (§35)
5. Report karega

NO micro-management. Agent efficient + active.
