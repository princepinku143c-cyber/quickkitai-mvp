# QuickKitAI — Live Browser System Documentation (A to Z)

**Version:** 1.0 | **Date:** 2026-08-05 | **Status:** LIVE & STABLE

---

## 🎯 What This System Does

QuickKitAI gives the user a **real interactive browser** they can control from their phone, plus an AI agent (Hermes/swarm) that can also control the same browser. The user logs into their own accounts (LinkedIn, Instagram, YouTube, X, etc.) and the AI saves the session.

The system runs on a Linux VPS at `/opt/data/quickkitai_mvp/` with **no extra cost** (free-only, no billing).

---

## 📊 Current Live Status (Verified 2026-08-05)

| Component | Status |
|---|---|
| Cloudflare tunnel | ✅ Running (3 procs) |
| Dashboard (FastAPI :8803) | ✅ Running |
| Xvfb display :99 | ✅ Running |
| Chrome browser (on :99) | ✅ Running |
| x11vnc server (:5900) | ✅ Running |
| websockify/noVNC (:6081) | ✅ Running |
| External URL `/vnc` | ✅ 307 → launcher |
| Launcher page | ✅ 200 |
| WebSocket (wss) | ✅ PASS (RFB 1280×800) |
| Watchdog (every 2 min) | ✅ Active |

---

## 🔗 User Access

- **Main link:** `https://dashboard.quickkitai.com/vnc`
- Redirects to: `/vnc/vnc_launcher.html` (custom noVNC launcher)
- WebSocket: `wss://dashboard.quickkitai.com/vnc-ws/websockify` (direct through Cloudflare)

---

## 🏗️ Architecture (4-layer chain)

```
┌─────────────────────────────────────────────────────────┐
│  USER (Phone/Laptop browser)                            │
│  Opens https://dashboard.quickkitai.com/vnc             │
│  → noVNC launcher loads (real-time VNC canvas)          │
│  → user taps/clicks/types (real keyboard + mouse)       │
└──────────────────────────┬──────────────────────────────┘
                           │ wss (WebSocket, encrypted)
┌──────────────────────────▼──────────────────────────────┐
│  CLOUDFLARE TUNNEL (cloudflared, :0)                     │
│  ingress rules → dashboard /vnc-ws → ...                  │
└──────────────────────────┬──────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────┐
│  DASHBOARD (FastAPI/uvicorn :8803, run_dashboard.py)     │
│  • Serves dashboard + proxies /vnc static to :6081        │
│  • CF path /vnc-ws routed directly to :6081 (websockify)  │
└──────────────────────────┬──────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────┐
│  VNC CHAIN (localhost)                                    │
│  websockify :6081  →  x11vnc :5900  →  Xvfb :99           │
│                                    └→ Chrome (headful)    │
│                                                            │
│  Xvfb :99 creates virtual display 1280×800                 │
│  Chrome runs on :99 (real browser)                         │
│  x11vnc shares :99 as VNC server                           │
│  websockify bridges WebSocket ↔ VNC                        │
└─────────────────────────────────────────────────────────┘
```

---

## 📁 File Structure

```
/opt/data/quickkitai_mvp/
├── run_dashboard.py              # FastAPI dashboard runner (port 8803)
├── dashboard_full.py             # Main dashboard app (FastAPI)
├── cloudflared/config.yml        # Cloudflare tunnel ingress rules
├── setup_cf_security_headers.py  # CF CSP/security headers (must allow noVNC)
├── social/
│   ├── live_vnc_chrome.py        # Simple browser (screenshot+URL bar) :6080
│   ├── vnc_chrome_launch.py      # Headful Chrome on Xvfb :99
│   ├── vnc_launcher.html         # Custom noVNC launcher page (REAL VNC)
│   ├── start_vnc_chain.sh        # VNC chain start script
│   ├── vnc_watchdog.sh           # Auto-restart watchdog (every 2 min)
│   ├── vnc_pilot.py              # Alternative VNC pilot
│   ├── vnc_local/                # Extracted noVNC/x11vnc binaries (no-root)
│   │   └── usr/bin/{x11vnc,xdpyinfo,...}
│   │   └── usr/share/novnc/      # noVNC web client
│   └── *.log / *.pids            # Runtime logs
```

---

## ⚙️ How Each Component Works

### 1. Cloudflare Tunnel (`cloudflared/config.yml`)
```yaml
tunnel: a1ae02e9-2da7-406d-a84f-f451de9ea12d
credentials-file: /opt/data/profiles/swarm/.cloudflared/a1ae02e9-2da7-406d-a84f-f451de9ea12d.json
ingress:
  - hostname: dashboard.quickkitai.com
    path: /vnc-ws
    service: http://127.0.0.1:6081
  - hostname: dashboard.quickkitai.com
    service: http://127.0.0.1:8803
  - service: http_status:404
```
- `/vnc-ws/*` → routed **directly** to websockify (6081) so WebSocket binary passes uncorrupted.
- Everything else → dashboard (8803).

### 2. Dashboard (FastAPI `run_dashboard.py`)
```python
import socket
import uvicorn
import dashboard_full

class ReuseConfig(uvicorn.Config):
    def configure_socket(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
        except (AttributeError, OSError):
            pass
        sock.bind((self.host, self.port))
        sock.listen(self.backlog)
        sock.set_inheritable(True)
        self.sock = sock

if __name__ == "__main__":
    config = ReuseConfig(app=dashboard_full.app, host="0.0.0.0",
                         port=8803, workers=1, log_level="info")
    server = uvicorn.Server(config)
    server.run()
```
Inside `dashboard_full.py`:
- `/vnc` → redirect to `/vnc/vnc_launcher.html`
- `/vnc/{path}` → proxy static files to `127.0.0.1:6081`
- WebSocket `/vnc-ws/*` bypassed (goes direct via Cloudflare)

### 3. VNC Chrome Launcher (`social/vnc_chrome_launch.py`)
```python
#!/usr/bin/env python3
import os, time
os.environ["DISPLAY"] = ":99"
from playwright.sync_api import sync_playwright

pw = sync_playwright().start()
browser = pw.chromium.launch(headless=False,
    args=["--no-sandbox","--disable-gpu","--disable-dev-shm-usage",
          "--window-size=1280,800"])
ctx = browser.new_context(user_agent="Mozilla/5.0 ...", viewport={"width":1280,"height":800})
page = ctx.new_page()
page.goto("https://www.linkedin.com", wait_until="domcontentloaded", timeout=30000)
print("chrome ready, linkedin loaded", flush=True)
while True:
    time.sleep(3600)
```

### 4. VNC Chain Start (`social/start_vnc_chain.sh`)
```bash
#!/bin/bash
BASE="/opt/data/quickkitai_mvp/social"
VNC="$BASE/vnc_local"
PY="/opt/data/quickkitai_mvp/.venv/bin/python"
WS="/opt/data/quickkitai_mvp/.venv/bin/websockify"
export LD_LIBRARY_PATH="$VNC/usr/lib/x86_64-linux-gnu"

pkill -9 -f 'Xvfb :99'; pkill -9 -f x11vnc; pkill -9 -f websockify; pkill -9 -f vnc_chrome_launch; sleep 2
/usr/bin/Xvfb :99 -screen 0 1280x800x24 -ac >$BASE/vnc_xvfb.log 2>&1 &
sleep 3
DISPLAY=:99 $PY $BASE/vnc_chrome_launch.py >$BASE/vnc_chrome.log 2>&1 &
sleep 10
$VNC/usr/bin/x11vnc -display :99 -nopw -forever -shared -rfbport 5900 >$BASE/vnc_x11vnc.log 2>&1 &
sleep 3
$WS 6081 --web $VNC/usr/share/novnc 127.0.0.1:5900 >$BASE/vnc_ws.log 2>&1 &
echo "VNC chain started"
```

### 5. Watchdog (`social/vnc_watchdog.sh`)
Checks every 2 minutes (via PM2 cron) whether all 4 chain processes are alive. If any is down, kills all and restarts the full chain. This **prevents the "Internal Server Error"** from recurring.

### 6. noVNC Launcher (`social/vnc_launcher.html`)
Custom page that:
- Loads `core/rfb.js` as an **ES module** (`import RFB from ...`)
- Opens `wss://.../vnc-ws/websockify` (correct noVNC 1.x URL constructor)
- Shows status "● connected" when live
- Full-screen VNC canvas (real keyboard + mouse)

Example core JS:
```javascript
import RFB from '/vnc/core/rfb.js';
const url = (location.protocol === 'https:' ? 'wss' : 'ws') + '://'
            + location.hostname + (location.port ? ':' + location.port : '')
            + '/vnc-ws/websockify';
const rfb = new RFB(document.getElementById('screen'), url);
rfb.viewOnly = false;
rfb.scaleViewport = true;
rfb.addEventListener('connect', () => { status.textContent = '● connected'; });
```

### 7. Simple Browser (`social/live_vnc_chrome.py`, port 6080)
Alternative lighter approach: screenshot + URL bar + click-to-tap + command box. Routes:
- `/` → browser UI (URL bar, back/forward/refresh, command box)
- `/api/nav` → navigate URL bar
- `/api/history` → back/forward
- `/api/tap` → click at coordinates (click-to-tap)
- `/api/type` → type text into focused field
- `/api/cmd` → `open xxx.com`, `post "text"`, `save`, `login-google`
- `/live/live_shot.png` → live screenshot
- `/api/status` → worker/cookie status

---

## 🎛️ Key Decisions & Lessons Learned

1. **Use the REAL VNC approach (`/vnc`)** — it gives the user real keyboard+mouse, feels like desktop Chrome. The screenshot approach (`/live`) works but typing is manual.
2. **WebSocket must bypass FastAPI proxy** — a FastAPI websocket bridge caused `1006`/stall errors. Routing `/vnc-ws` directly to websockify through Cloudflare fixes it.
3. **CSP must allow `'unsafe-inline'` + `wss://*.quickkitai.com`** — Cloudflare security headers blocked noVNC's inline autoconnect script → loading spinner. Fixed in `setup_cf_security_headers.py`.
4. **noVNC 1.x uses URL-based constructor** `new RFB(target, url)` — the old `(host, port)` signature silently failed.
5. **`libvncserver` and friends needed `apt-get download` + `dpkg-deb -x`** (no root) + `LD_LIBRARY_PATH`.
6. **Watchdog is essential** — without it the chain can partially die and produce `500 Internal Server Error`.
7. **Port binding conflicts** — multiple dashboard/VNC processes cause `Errno 98`. Always kill all before restart (PM2 or `pkill`).

---

## 🧪 Test Verification

| Test | Method | Result |
|---|---|---|
| External page | `curl -I https://.../vnc/` | 307 |
| Launcher | `curl .../vnc/vnc_launcher.html` | 200 |
| WebSocket+RFB | Python `websockets` → RFB 003.008 | PASS |
| Framebuffer | RFB handshake | 1280×800 |
| Real browser | Playwright → `● connected` | PASS |
| Screen content | screenshot + vision | LinkedIn rendered |
| Repeat stability | 3× cycles | all PASS |

---

## 🔒 Security

- **User logs into own accounts** (AI does NOT enter credentials).
- Session saved via Playwright `storage_state` (cookies) → `social/auth_state_linkedin.json`.
- All traffic goes through Cloudflare (HTTPS/wss).
- No billing; free-only stack.
- Credentials stored in vault (`vault/credentials.json`) — never logged.

---

## 🚀 Start / Restart Commands

```bash
# Start VNC chain
bash /opt/data/quickkitai_mvp/social/start_vnc_chain.sh

# Watchdog (PM2 cron, every 2 min)
pm2 start /opt/data/quickkitai_mvp/social/vnc_watchdog.sh --name vnc-watchdog \
    --cron-restart '*/2 * * * *' --no-autorestart

# Dashboard
/opt/data/quickkitai_mvp/.venv/bin/python /opt/data/quickkitai_mvp/run_dashboard.py

# Cloudflare tunnel
pkill -9 -f cloudflared; sleep 3
setsid nohup /opt/data/bin/cloudflared tunnel --config /opt/data/quickkitai_mvp/cloudflared/config.yml run \
    > /opt/data/quickkitai_mvp/logs/cloudflared.log 2>&1 &
```

---

## ✅ Final Status

The system is **LIVE and STABLE**. User accesses a real interactive Chrome browser at:
`https://dashboard.quickkitai.com/vnc`

Logs into their own accounts, and the AI saves sessions for automation. Full backup + this documentation delivered.