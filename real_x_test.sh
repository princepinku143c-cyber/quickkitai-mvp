#!/bin/bash
export DISPLAY=:99
pkill -f "Xvfb :99" 2>/dev/null
pkill -f "remote-debugging-port=9222" 2>/dev/null
pkill -f google-chrome 2>/dev/null
sleep 2
Xvfb :99 -screen 0 1366x768x24 > /tmp/xvfb_r.log 2>&1 &
sleep 3
CHROME=/usr/bin/google-chrome-stable
"$CHROME" --no-sandbox --disable-dev-shm-usage --remote-debugging-port=9222 --window-size=1280,800 "about:blank" > /tmp/chrome_r.log 2>&1 &
sleep 6
# Blocking playwright screenshot via CDP
cd /opt/data/quickkitai_mvp
.venv-vnc/bin/python - <<'PY'
from playwright.sync_api import sync_playwright
import time
try:
    with sync_playwright() as p:
        b = p.chromium.connect_over_cdp("http://127.0.0.1:9222")
        ctx = b.contexts[0] if b.contexts else b.new_context()
        pg = ctx.new_page()
        pg.goto("https://furnishings-verbal-august-injuries.trycloudflare.com", timeout=30000)
        time.sleep(5)
        pg.screenshot(path="/opt/data/quickkitai_mvp/real_shot.png", full_page=False)
        print("SHOT_OK")
        b.close()
except Exception as e:
    print("SHOT_FAIL", str(e)[:100])
PY
echo "EXIT_DONE" >> /tmp/real_status.txt
