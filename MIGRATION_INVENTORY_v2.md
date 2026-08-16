# QuickKitAI System — A-to-Z COMPLETE Inventory (REFINED v2)
Generated: 2026-08-12 | Swarm Coordinator

> REFINED: First version missed real agents, blogs, cron jobs, configs, features.
> This v2 captures ACTUAL files found via deep audit. Nothing deleted.

---

## 1. AGENT PROFILES (10) — `/opt/data/profiles/`
swarm, core, sales, marketing, lead_intake, crm_sync, analytics, intel, ops, support

## 2. ACTUAL AGENT CODE FILES — `/opt/data/quickkitai_mvp/agents/`
greeting_agent_agent.py, framework_skills.py, seo_agent.py, kill_cascade.py,
system_watchdog_agent.py, chat_agent.py, canary_deploy.py, rtagent_live01_agent.py,
memory_health.py, agent_memory.py, analytics_agent.py, approval_system.py,
agent_registry.py, marketing_agent.py, skill_auto_matcher.py, planner_agent.py,
multitenant_billing.py, youtube_agent.py, smart_skills.py, agent_monitor.py
(+ agents_adk/, agents_factory/, 5_features_explained.md, 8_features_explained.md)

## 3. SKILLS (23 categories) — `/opt/data/profiles/swarm/skills/`
[see v1 list] Custom must-preserve: context-continuity-dual-task,
verify-media-output-before-deliver, quickkitai-verify-before-deliver,
quickkitai-dashboard-ops, quickkitai-live-browser-control, quickkitai-external-tunnel,
cloudflare-tunnel-expose, kanban-rich, moa-vote, telegram-groups,
quickkitai-content-engine, quickkitai-ops-stability

## 4. PYTHON VENVS (6)
quickkitai_mvp/.venv (314), .venv-dashboard (44), .venv-tts (41),
.venv-features, social/.venv, social/yt_venv (7)

## 5. NODE PROJECTS (7)
dashboard-react, repo_golden, quickkitai_mvp(root), profiles/swarm,
twenty-crm, gbrain, gbrain/admin

## 6. PM2 PROCESSES (4)
dashboard-full, dashboard-react, agent-manager, hermes-gateway

## 7. CUSTOM SCRIPTS — `/opt/data/bin/`
cfd, cfd_bin, cloudflared, qt_start, run_cf_url.sh,
start_laptop_cdp.sh, start_laptop_cf.sh, tirith

## 8. SYSTEM TOOLS
ffmpeg, node, npm, uv, git-crypt, python3-venv, bun

## 9. SUBSYSTEMS (background)
Dashboard (nginx:8083→React:8802+Live:6080+websockify:6081),
VNC (x11vnc:5900+noVNC), Tunnel (cloudflared→laptop-cdp.quickkitai.com),
CRM (Twenty docker-compose), Memory (GBrain+Honcho),
Watchdog (a803bebc 5min PM2/tunnel), 24x7 (85e9944 2h),
VNC Auto-Heal (071ba0f09bbc 5min)

## 10. CRON JOBS (10 total)
| ID | Name | Schedule | State |
|---|---|---|---|
| 0f747abc | Daily Rank Check | 0 6 * * * | paused |
| 674c419 | Stability Watchdog | 0 */2 * * * | paused |
| e476384 | Watchdog 5min (OLD) | 0 * * * * | paused |
| b81ee534 | Daily 6AM Hard Checkup | 0 6 * * * | paused |
| 5941b847 | State Backup | 0 6 * * * | paused |
| 85e9944 | 24x7 Watchdog | 0 */2 * * * | paused |
| 59a5111 | Start Quick Tunnel | once | completed |
| 166bfae | Weekly Content Engine | 0 9 * * 1,4 | ACTIVE |
| 071ba0f | VNC-Live Auto-Heal | */5 * * * * | ACTIVE |
| a803bebc | PM2+Tunnel Auto-Heal | */5 * * * * | ACTIVE |

## 11. BLOG POSTS (10+) — `/opt/data/quickkitai_mvp/content/`
blog-post-best-ai-platform-for-business-automation-in-2024.md
blog_post_2.md
blog-post-boost-sales-with-custom-ai-agents-a-business-guide.md
blog-post-ai-lead-generation-automate-boost-your-sales-funnel.md
blog-post-how-ai-agents-for-business-boost-efficiency.md
blog_post_1.md
blog-post-what-is-a-multi-agent-ai-system-the-future-of-automation.md
blog-post-how-business-ai-automation-drives-growth-in-2024.md
blog-post-supercharge-your-business-with-an-ai-employee.md
blog-post-supercharge-your-pipeline-with-sales-automation-ai.md
(→ Published to quickkitai.com via Content Engine)

## 12. N8N WORKFLOWS
/opt/data/quickkitai_mvp/n8n_workflows/lead_sync.json (→ remote n8n :5678)

## 13. CONFIG FILES — `/opt/data/quickkitai_mvp/`
agent_defs_custom.json, agent_permissions_override.json, agent_skills_override.json,
cloudflared_vnc_config.yml, cloudflared_vnc_creds.json, dash_tunnel_creds.json,
docker-compose.yml, event_mapping.json, kanban_board.json, package.json,
package-lock.json, pending_tasks.json, prometheus.yml, vnc_tunnel_creds.json,
watchdog_state.json, nginx-dashboard-react.conf

## 14. SOCIAL OUTPUTS — `/opt/data/quickkitai_mvp/social/`
qk_pika_audio_agent.mp4 (30s video), thumb_v2.png, qk_subtitles.srt,
yt_final_upload.md, insta_final_post.md, x_final_post.md,
yt_upload_v2.py, ig_reel_upload_ready.js, x_post_agent3.py, cdp_profile/

## 15. MIGRATION TOOLKIT (NEW)
export.sh, import.sh, verify.sh, deploy.sh, MIGRATION_INVENTORY.md (v1)

## 16. RULES
/opt/data/.hermes.md (permanent, auto-injected)

## 17. SECRETS (git-crypt)
CRM API key, Cloudflare token+account, tunnel creds, YT/IG/X sessions,
Hermes .env, docker-compose env, vnc_tunnel_creds.json

## 18. STORAGE
profiles/: 6.8G | quickkitai_mvp: 9.8G | bin:172M | bun_bin:89M
Smart copy: ~4G | Full rsync: ~17G

---
*REFINED v2 — captures actual agents, blogs, cron, configs missed in v1.*
*Migration toolkit (export/import/verify/deploy) uses this map.*
