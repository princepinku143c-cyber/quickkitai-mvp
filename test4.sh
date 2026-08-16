#!/bin/bash
export DISPLAY=:99
Xvfb :99 -screen 0 1366x768x24 > /tmp/xvfb_test.log 2>&1 &
sleep 3
CHROME=/root/.cache/ms-playwright/chromium-1234/chrome-linux64/chrome
URL="https://furnishings-verbal-august-injuries.trycloudflare.com"
OUT=/opt/data/quickkitai_mvp/test4.png
pkill -f "remote-debugging-port=9222" 2>/dev/null
pkill -f chrome 2>/dev/null
sleep 2
"$CHROME" --headless=new --no-sandbox --disable-gpu --disable-dev-shm-usage --screenshot=$OUT --window-size=1280,800 --virtual-time-budget=8000 "$URL" 2>/tmp/test4.err
echo "EXIT=$?" >> /tmp/test4_status.txt
wc -c $OUT >> /tmp/test4_status.txt 2>/dev/null || echo "NOFILE" >> /tmp/test4_status.txt
