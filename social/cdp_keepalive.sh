#!/bin/bash
# Keep VPS Chrome CDP alive - auto-restart loop
while true; do
  if ! curl -s -m 3 http://127.0.0.1:9222/json/version >/dev/null 2>&1; then
    pkill -9 -f "remote-debugging-port=9222" 2>/dev/null
    sleep 2
    export DISPLAY=:99
    if ! pgrep -f "Xvfb :99 " >/dev/null; then
      Xvfb :99 -screen 0 1280x800x24 >/dev/null 2>&1 &
      sleep 3
    fi
    CHROME_BIN="/opt/data/profiles/swarm/home/.cache/ms-playwright/chromium-1228/chrome-linux64/chrome"
    PROFILE="/opt/data/quickkitai_mvp/social/cdp_profile"
    mkdir -p "$PROFILE"
    nohup "$CHROME_BIN" --remote-debugging-port=9222 --user-data-dir="$PROFILE" --no-sandbox --disable-gpu --disable-dev-shm-usage --window-size=1280,800 about:blank >/opt/data/quickkitai_mvp/social/chrome_cdp.log 2>&1 &
  fi
  sleep 30
done
