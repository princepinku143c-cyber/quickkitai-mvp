#!/bin/bash
CHROME=/root/.cache/ms-playwright/chromium-1234/chrome-linux64/chrome
URL="https://furnishings-verbal-august-injuries.trycloudflare.com"
OUT=/opt/data/quickkitai_mvp/test5.png
pkill -f "remote-debugging-port=9222" 2>/dev/null
pkill -f chrome 2>/dev/null
sleep 2
"$CHROME" --headless --no-sandbox --use-angle=swiftshader --disable-dev-shm-usage --screenshot=$OUT --window-size=1280,800 --virtual-time-budget=8000 "$URL" 2>/tmp/test5.err
echo "EXIT=$?" >> /tmp/test5_status.txt
wc -c $OUT >> /tmp/test5_status.txt 2>/dev/null || echo "NOFILE" >> /tmp/test5_status.txt
