#!/bin/bash
# Self-contained screenshot script - runs via nohup, writes status to file
CHROME=/root/.cache/ms-playwright/chromium-1234/chrome-linux64/chrome
URL="https://furnishings-verbal-august-injuries.trycloudflare.com"
OUT=/opt/data/quickkitai_mvp/final3.png
pkill -f "remote-debugging-port=9222" 2>/dev/null
pkill -f chrome 2>/dev/null
sleep 2
"$CHROME" --headless=new --no-sandbox --disable-gpu --disable-dev-shm-usage --use-gl=angle --use-angle=swiftshader --screenshot=$OUT --window-size=1280,800 --virtual-time-budget=8000 "$URL" 2>/tmp/final3.err
echo "EXIT=$?" >> /tmp/final3_status.txt
wc -c $OUT >> /tmp/final3_status.txt 2>/dev/null || echo "NOFILE" >> /tmp/final3_status.txt
