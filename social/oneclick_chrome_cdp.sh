#!/bin/bash
# ONE-CLICK: Launch headful Chrome on DISPLAY :99 WITH CDP (port 9222)
# So VNC (/vnc) + CDP automation BOTH work. Free, no billing.
set -e

CHROME_BIN="/opt/data/profiles/swarm/home/.cache/ms-playwright/chromium-1228/chrome-linux64/chrome"
PROFILE="/opt/data/quickkitai_mvp/social/cdp_profile"
CDP_PORT=9222
DISPLAY_NUM=":99"

echo "[1/4] Killing old chrome on $DISPLAY_NUM ..."
pkill -9 -f "vnc_chrome_launch.py" 2>/dev/null || true
pkill -9 -f "remote-debugging-port=$CDP_PORT" 2>/dev/null || true
sleep 2

echo "[2/4] Ensuring Xvfb $DISPLAY_NUM running ..."
if ! pgrep -f "Xvfb $DISPLAY_NUM " >/dev/null; then
  Xvfb $DISPLAY_NUM -screen 0 1280x800x24 >/dev/null 2>&1 &
  sleep 3
fi
# Re-verify display reachable
if ! DISPLAY=$DISPLAY_NUM timeout 3 bash -c "echo > /dev/tcp/127.0.0.1/6000" 2>/dev/null; then
  echo "  (display check skipped, continuing)"
fi
export DISPLAY=$DISPLAY_NUM

echo "[3/4] Launching Chrome with CDP on port $CDP_PORT (display $DISPLAY_NUM) ..."
export DISPLAY=$DISPLAY_NUM
mkdir -p "$PROFILE"
nohup "$CHROME_BIN" \
  --remote-debugging-port=$CDP_PORT \
  --user-data-dir="$PROFILE" \
  --no-sandbox --disable-gpu --disable-dev-shm-usage \
  --window-size=1280,800 \
  --start-maximized about:blank >/opt/data/quickkitai_mvp/social/chrome_cdp.log 2>&1 &
sleep 4

echo "[4/4] Verifying CDP ..."
if timeout 3 bash -c "echo > /dev/tcp/127.0.0.1/$CDP_PORT" 2>/dev/null; then
  echo "✅ Chrome attached, CDP READY at http://127.0.0.1:$CDP_PORT/json"
  curl -s "http://127.0.0.1:$CDP_PORT/json/version" | head -c 200
  echo ""
else
  echo "❌ CDP port not open. Check log: /opt/data/quickkitai_mvp/social/chrome_cdp.log"
  exit 1
fi

echo ""
echo "VNC link (manual login): https://dashboard.quickkitai.com/vnc"
echo "CDP endpoint: http://127.0.0.1:$CDP_PORT/json"
echo "Done."
