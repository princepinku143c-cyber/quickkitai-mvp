#!/bin/bash
export DISPLAY=:99
pkill -f "Xvfb :99" 2>/dev/null || true
pkill -f "remote-debugging-port=9222" 2>/dev/null || true
pkill -f google-chrome 2>/dev/null || true
pkill -f chrome 2>/dev/null || true
sleep 2
Xvfb :99 -screen 0 1366x768x24 > /tmp/xvfb_pw.log 2>&1 &
sleep 3
cd /opt/data/quickkitai_mvp
.venv-vnc/bin/python - <<'PY' >> /tmp/pw_shot.log 2>&1
from playwright.sync_api import sync_playwright
import time
URL="https://furnishings-verbal-august-injuries.trycloudflare.com"
with sync_playwright() as p:
    b = p.chromium.launch(headless=False, args=["--no-sandbox","--disable-dev-shm-usage","--disable-gpu"])
    pg = b.new_page(viewport={"width":1366,"height":768})
    pg.goto(URL, wait_until="networkidle", timeout=30000)
    time.sleep(6)
    # screenshot via playwright
    pg.screenshot(path="/opt/data/quickkitai_mvp/pw_shot.png", full_page=False)
    print("PW_SHOT_OK")
    b.close()
PY
echo "DONE" >> /tmp/pw_shot.log
