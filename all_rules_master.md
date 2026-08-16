# 📋 QUICKKITAI — ALL RULES (Master List)

## 🔊 VOICE RULES (§18, §34):
- Voice = `hi-IN-MadhurNeural` (Edge TTS), **+0% natural speed** (NOT +60%/1.25x — user rejected fast as "robot/web-like")
- Text simple Hindi/Hinglish bolna, **NO symbols in voice** (underscore/hyphen sun ke dimag kharab)
- Technical details (code, paths, `_` `-` `@`) = **sirf text mein**, voice mein nahi
- Voice = simple baat ("kaam ho gaya", "sunno"), Text = full detail
- Deliver as `sendVoice` (Telegram voice message, speed control 0.5x-2x) — NOT file attachment

## 🗑️ WASTAGE RULE (§33):
- Jo bhi install/test karein, verify karo use ho raha hai ya nahi
- Useless = delete with permission (space waste nahi)
- ChatTTS (5GB) deleted — Hindi nahi boli
- xtts_venv, bun_extract deleted

## 🛡️ SAFETY RULES:
- §20: Research+policy only, NO impl without 3x approval
- §21: NO silent impl — research+PDF+memory only, code only after 3x approve
- §19: Dashboard-first ops, root via webhook, verify LIVE
- §16: 3-tier re-verify, test actual content not just /health

## 💰 COST RULES:
- §28: NO billing EVER, all FREE only
- VPS normal load OK, NEVER Ollama/SD heavy models
- Free image gen = Pollinations.ai, FAL blocked

## 🤖 AGENT RULES:
- §15: Jab achha workflow prove ho, skill banao
- Max 3 parallel leaf agents
- Mid-session [OUT-OF-BAND] safe (direct command)
- Each subagent isolated, 1 summary return

## 🧠 MEMORY RULES:
- 5 layers: MEMORY.md, USER.md, activity_log, GBrain, Honcho, session_search
- Compress (git/FTS5/PGLite), NO delete, instant
- activity_log append-only, git compress

## 🌐 ACCESS:
- §8: Dashboard https://dashboard.quickkitai.com
- §10: Root webhook 172.17.0.1:9001 (this machine), VPS 200.97.174.111:9200 (listener)
- §9: PM2 for process, NO crontab

## 📊 SYSTEM STATE:
- 34 agents, 24x7 watchdog
- Honcho live (VPS:8000), GBrain (this machine)
- 3 features: Cross-Agent, Rich Kanban, Early-Stop
- Madhur voice finalized

## ⚠️ PENDING:
- Voice sendVoice fix (chat_id chahiye)
- 2 items: AEO Schema, Content Engine
- 5 features: MoA, TG Groups, GBrain Emails, Excel, Agg/Ref
- GitHub old memory delete

---
**Last Updated: 2026-08-07**
