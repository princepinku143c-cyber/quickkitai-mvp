# QuickKitAI System — A-to-Z Migration Inventory & Documentation
Generated: 2026-08-12 | By: Swarm Coordinator

> Purpose: Complete list of EVERYTHING in the system so migration to new VPS is 100% reproducible.
> Nothing deleted. This is a MAP of what exists.

---

## 1. AGENT PROFILES (10) — `/opt/data/profiles/`
| Profile | Role |
|---|---|
| swarm | Main orchestrator (Swarm Coordinator) |
| core | Core agent |
| sales | Sales agent |
| marketing | Marketing agent |
| lead_intake | Lead capture |
| crm_sync | CRM sync |
| analytics | Analytics |
| intel | Intelligence |
| ops | Operations |
| support | Support agent |

## 2. SKILLS (23 categories) — `/opt/data/profiles/swarm/skills/`
apple, autonomous-ai-agents, creative, data-science, devops, email, github,
hermes-desktop-plugins, karpathy-coding-guidelines, media, mlops, note-taking,
productivity, quickkitai, quickkitai-agency-toolkit, quickkitai-agent-governance,
quickkitai-deployment-ops, quickkitai-vps-laptop-tunnel-cdp, research, smart-home,
social-media, software-development, yuanbao

**Custom QuickKitAI skills (must-preserve):**
- context-continuity-dual-task (NEW — dual task rule)
- verify-media-output-before-deliver
- quickkitai-verify-before-deliver
- quickkitai-dashboard-ops, quickkitai-live-browser-control
- quickkitai-external-tunnel, cloudflare-tunnel-expose
- kanban-rich, moa-vote, telegram-groups

## 3. PYTHON VENVS (6) — pip packages
| Venv | Packages | Purpose |
|---|---|---|
| quickkitai_mvp/.venv | 314 | Main dashboard + agents |
| quickkitai_mvp/.venv-dashboard | 44 | Dashboard API |
| quickkitai_mvp/.venv-tts | 41 | TTS/voice |
| quickkitai_mvp/.venv-features | ? | Features |
| social/.venv | ? | YouTube upload |
| social/yt_venv | 7 | YT v2 |

## 4. NODE PROJECTS (7) — package.json
- quickkitai_mvp/dashboard-react (React UI)
- quickkitai_mvp/repo_golden
- quickkitai_mvp (root)
- profiles/swarm (Hermes)
- twenty-crm (CRM)
- gbrain/admin + gbrain (Memory stack)

## 5. PM2 PROCESSES (4 online)
| Name | Status |
|---|---|
| dashboard-full | online |
| dashboard-react | online |
| agent-manager | online |
| hermes-gateway | online (783 restarts — watchdog active) |

## 6. CUSTOM SCRIPTS — `/opt/data/bin/`
cfd, cfd_bin, cloudflared, qt_start, run_cf_url.sh,
start_laptop_cdp.sh, start_laptop_cf.sh, tirith

## 7. SYSTEM TOOLS (new server must install)
ffmpeg, node, npm, uv, git-crypt, python3-venv, bun (bun_bin)

## 8. SUBSYSTEMS (background)
- **Dashboard**: nginx :8083 → React + :8802 API + :6080 Live + :6081 websockify
- **VNC**: x11vnc :5900 + noVNC :6081 (via start_chrome_vnc.sh)
- **Tunnel**: cloudflared → laptop-cdp.quickkitai.com (VPS PID running)
- **CRM**: Twenty CRM (docker-compose at /opt/data/twenty-crm)
- **Memory**: GBrain + Honcho (/opt/data/gbrain, /opt/data/honcho-self-hosted)
- **Watchdog**: Cron job a803bebc (PM2 + tunnel auto-heal 5min)
- **24x7 Monitor**: Cron 85e9944 (agents/dashboard/crm/n8n every 2h)

## 9. SECRETS (git-crypt encrypt — NEVER plain)
- CRM API key
- Cloudflare token + account ID
- Tunnel creds (fcd567bf...)
- YouTube/IG/X sessions (cdp_profile cookies)
- Hermes .env (gateway tokens)

## 10. RULES — `/opt/data/.hermes.md`
Permanent rules file (auto-injected). Must copy as-is.

## 11. MIGRATION STEPS (web-research based)
1. Old: `hermes backup` → brain zip
2. Old: rsync /opt/data → new (exclude caches/backups)
3. Old: git-crypt init + push secrets
4. New: apt install ffmpeg node npm uv git-crypt
5. New: hermes import
6. New: git clone + git-crypt unlock
7. New: pip install -r requirements.txt + npm install
8. New: ./deploy.sh (PM2 + tunnel + dashboard)
9. Verify: 24h monitor CPU/RAM, services up, dashboard 200

## 12. STORAGE (current)
- profiles/: 6.8G (swarm 6.7G = java21+zap+.bun+chrome+backups)
- quickkitai_mvp: 9.8G
- bin: 172M, bun_bin: 89M
- Smart copy transfer: ~4G | Full rsync: ~17G

---
*Nothing deleted. This doc is the MAP. Migration toolkit (export.sh/import.sh/verify.sh) uses this.*
