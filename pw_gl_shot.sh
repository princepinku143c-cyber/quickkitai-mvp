#!/bin/bash
export DISPLAY=:99
pkill -9 -f "Xvfb :99" 2>/dev/null || true
pkill -9 -f google-chrome 2>/dev/null || true
pkill -9 -f chrome 2>/dev/null || true
sleep 3
Xvfb :99 -screen 0 1366x768x24 > /tmp/xvfb_g.log 2>&1 &
sleep 4
cd /opt/data/quickkitai_mvp
.venv-vnc/bin/python - <<'PY' >> /tmp/pw_g.log 2>&1
from playwright.sync_api import sync_playwright
import time
URL="https://furnishings-verbal-august-injuries.trycloudflare.com"
with sync_playwright() as p:
    # NO --disable-gpu, let software GL in Xvfb handle it
    b = p.chromium.launch(headless=False, args=["--no-sandbox","--disable-dev-shm-usage","--use-gl=swiftshader","--use-angle=swiftshader"])
    pg = b.new_page(viewport={"width":1366,"height":768})
    pg.goto(URL, wait_until="networkidle", timeout=30000)
    time.sleep(8)
    pg.screenshot(path="/opt/data/quickkitai_mvp/pw_g_shot.png", full_page=False)
    print("PW_G_OK")
    b.close()
PY
echo "DONE" >> /tmp/pw_g.log
