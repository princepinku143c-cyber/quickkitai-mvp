#!/bin/bash
CHROME=/root/.cache/ms-playwright/chromium-1234/chrome-linux64/chrome
URL="https://furnishings-verbal-august-injuries.trycloudflare.com"
OUT=/opt/data/quickkitai_mvp/test3.png
pkill -f "remote-debugging-port=9222" 2>/dev/null
pkill -f chrome 2>/dev/null
sleep 2
xvfb-run -a -s "-screen 0 1366x768x24" "$CHROME" --headless=new --no-sandbox --disable-gpu --disable-dev-shm-usage --screenshot=$OUT --window-size=1280,800 --virtual-time-budget=8000 "$URL" 2>/tmp/test3.err
echo "EXIT=$?" >> /tmp/test3_status.txt
wc -c $OUT >> /tmp/test3_status.txt 2>/dev/null || echo "NOFILE" >> /tmp/test3_status.txt
