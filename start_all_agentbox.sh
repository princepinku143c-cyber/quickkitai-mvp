#!/bin/bash
# QuickKitAI Agent Box — Full Stack Startup (Dashboard + VNC + Tunnel)
# Run on boot via cron @reboot or manually
set -e
BASE=/opt/data/quickkitai_mvp
cd "$BASE"

echo "[$(date)] QuickKitAI stack starting..."

# 1. Kill stale
pkill -f "dashboard_full.py" 2>/dev/null || true
pkill -f "Xvfb :99" 2>/dev/null || true
pkill -f "x11vnc" 2>/dev/null || true
pkill -f "websockify" 2>/dev/null || true
pkill -f "cloudflared tunnel" 2>/dev/null || true
sleep 3

# 2. Dashboard backend (FastAPI :8802)
nohup ./.venv/bin/python dashboard_full.py > /tmp/dashboard_full.log 2>&1 &
echo "Dashboard PID: $!"

# 3. Xvfb virtual display :99
Xvfb :99 -screen 0 1366x768x24 > /tmp/xvfb_vnc.log 2>&1 &
sleep 2

# 4. Chrome on :99 (no-first-run to skip dialog)
CHROME=/opt/data/profiles/swarm/home/chrome/opt/google/chrome/chrome
[ -x "$CHROME" ] || CHROME=/opt/data/profiles/swarm/home/.agent-browser/browsers/chrome-151.0.7922.47/chrome
nohup "$CHROME" --no-sandbox --disable-gpu --display=:99 --start-maximized \
  --no-first-run --no-default-browser-check --disable-features=Translate \
  https://dashboard.quickkitai.com/ > /tmp/chrome_vnc.log 2>&1 &
echo "Chrome PID: $!"

# 5. x11vnc :5900
X11VNC_BIN=$BASE/social/vnc_local/usr/bin/x11vnc
export LD_LIBRARY_PATH=$BASE/social/vnc_local/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH
nohup "$X11VNC_BIN" -display :99 -rfbport 5900 -nopw -forever > /tmp/x11vnc.log 2>&1 &
echo "x11vnc PID: $!"

# 6. websockify :6081 -> :5900
nohup ./.venv/bin/websockify --web $BASE/social/vnc_local/usr/share/novnc \
  6081 localhost:5900 > /tmp/websockify.log 2>&1 &
echo "Websockify PID: $!"

# 7. Cloudflare tunnel
nohup /opt/data/bin/cloudflared tunnel --config \
  $BASE/cloudflared/agent-config.yml run > /tmp/cloudflared.log 2>&1 &
echo "Tunnel PID: $!"

sleep 10
echo "[$(date)] Stack started. Health check:"
curl -s -o /dev/null -w "Dashboard: %{http_code}\n" https://dashboard.quickkitai.com/api/health || true
curl -s -o /dev/null -w "VNC: %{http_code}\n" https://dashboard.quickkitai.com/vnc/vnc.html || true
