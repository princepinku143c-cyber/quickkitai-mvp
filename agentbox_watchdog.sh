#!/bin/bash
# QuickKitAI Agent Box Stack Watchdog
BASE=/opt/data/quickkitai_mvp
cd "$BASE"

# Check dashboard :8802
if ! curl -s -o /dev/null http://127.0.0.1:8802/api/health; then
  pkill -f dashboard_full.py 2>/dev/null; sleep 2
  nohup ./.venv/bin/python dashboard_full.py > /tmp/dashboard_full.log 2>&1 &
  echo "HEALED: dashboard"
fi

# Check Xvfb/x11vnc/websockify
if ! (pgrep -f "Xvfb :99" && pgrep -f x11vnc && pgrep -f websockify) >/dev/null; then
  pkill -f "Xvfb :99" 2>/dev/null; pkill -f x11vnc 2>/dev/null; pkill -f websockify 2>/dev/null; sleep 2
  Xvfb :99 -screen 0 1366x768x24 > /tmp/xvfb_vnc.log 2>&1 &
  sleep 2
  CHROME=/opt/data/profiles/swarm/home/chrome/opt/google/chrome/chrome
  [ -x "$CHROME" ] || CHROME=/opt/data/profiles/swarm/home/.agent-browser/browsers/chrome-151.0.7922.47/chrome
  nohup "$CHROME" --no-sandbox --disable-gpu --display=:99 --start-maximized --no-first-run --no-default-browser-check --disable-features=Translate https://dashboard.quickkitai.com/ > /tmp/chrome_vnc.log 2>&1 &
  X11VNC_BIN=$BASE/social/vnc_local/usr/bin/x11vnc
  export LD_LIBRARY_PATH=$BASE/social/vnc_local/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH
  nohup "$X11VNC_BIN" -display :99 -rfbport 5900 -nopw -forever > /tmp/x11vnc.log 2>&1 &
  nohup ./.venv/bin/websockify --web $BASE/social/vnc_local/usr/share/novnc 6081 localhost:5900 > /tmp/websockify.log 2>&1 &
  echo "HEALED: vnc-stack"
fi

# Check tunnel
if ! curl -s -o /dev/null https://dashboard.quickkitai.com/api/health; then
  pkill -f "cloudflared tunnel" 2>/dev/null; sleep 3
  nohup /opt/data/bin/cloudflared tunnel --config $BASE/cloudflared/agent-config.yml run > /tmp/cloudflared.log 2>&1 &
  echo "HEALED: tunnel"
fi

echo "Watchdog OK at $(date)"
