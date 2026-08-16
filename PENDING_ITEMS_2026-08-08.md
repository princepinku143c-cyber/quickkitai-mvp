# 📋 QUICKKITAI PENDING ITEMS (2026-08-08)

## ✅ COMPLETED TODAY:
1. ✅ Dashboard (React + Backend) deployed VPS — Public URL live
   - Frontend: nginx :8083 → /var/www/html (React dist)
   - Backend: uvicorn dashboard_full.py :8802 (login API)
   - Proxy: nginx /api/ → :8802
   - Login: `Prince pinku` / `***`
   - URL: https://furnishings-verbal-august-injuries.trycloudflare.com
2. ✅ Chrome CDP LIVE (VPS :9222, Chrome/151) — agent browser
3. ✅ tmux session `qk` persistent (dashboard + backend stable)

## ⏳ PENDING (Baad Mein Karna Hai):

### P1: VNC / noVNC (Original Goal) — PARTIAL DONE
- **Goal**: Tu agent ke VPS Chrome ko phone/laptop se dekh + control kar (live screen)
- **Free, no API cost**: noVNC browser-based, x11vnc, Xvfb ✅ (no billing)
- **Status**: 
  - ✅ x11vnc :5900 LIVE (setsid se detached)
  - ✅ websockify :6080 LIVE (noVNC web UI)
  - ✅ Xvfb :99 display running
  - ⏳ Public tunnel to 6080 — VPS listener drops long-running cloudflared
- **Action for USER**: VPS pe run `bash /opt/data/quickkitai_mvp/start_vnc.sh` (agent se background drop ho rahi)
  - Phir agent tunnel try karega ya tu IP:6080 direct access karega (firewall allow)
- **URL**: http://VPS_IP:6080/vnc.html (ya tunnel)

### P2: Agent Chrome mein "Apni Cheezein Add" (Free Tools)
- **Goal**: Agent ke Chrome mein free tools/scripts add kar (API cost na aaye)
- **Examples**: 
  - Free screenshot API (Microlink - no key)
  - Local Playwright scripts
  - Free social posting (QR-based, no billing)
- **Status**: Chrome CDP live hai, tools add karne ke liye ready

### P3: Dashboard Enhancements (Tu ne bola "bahut sare chiz bad mein")
- Dark theme polish ✅ (already good)
- Real-time agent data from agent_manager :8087 (backend already fetching)
- CRM iframe integration
- Analytics graphs (Overview page)
- Multi-client login (§22 - future, 70% done)
- Mobile responsive check

### P4: Free API Keys Integration (Web Search Findings)
- Groq (no card, Llama/Gemma free)
- HuggingFace (no card, serverless)
- Mistral free mode
- Cloudflare Workers AI (10k neurons/day)
- **Status**: Need keys from tu

### P5: Screenshot Proof (VPS GPU broken)
- VPS headless chrome blank (GPU/EGL issue)
- Free API (Microlink) login page capture karti hai (auth)
- **Action**: Tu manually login kar ke screenshot le, ya agent seeded login se le

### P6: Named Tunnel (dashboard.quickkitai.com)
- Quick tunnel working, named tunnel cert missing
- **Action**: cert.pem VPS docker volume mein hai, named tunnel configure kar

### P7: Laptop/Computer Chrome (Pending tuje run karna)
- `laptop_agent_setup.bat` ready (Windows)
- Tu run karega → agent tuje control karega

## 🔑 CREDENTIALS:
- Dashboard: `Prince pinku` / `***`
- Hermes basic-auth: `admin` / `rk-9f4aec15430cfed2`

## 📌 NOTES:
- VPS IP: 200.97.174.111, listener :9200
- tmux session: `qk` (persistent)
- Agent machine: /opt/data (separate from VPS)
- NO billing EVER, free-only
