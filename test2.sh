#!/bin/bash
CHROME=/usr/bin/chromium-browser
URL="https://furnishings-verbal-august-injuries.trycloudflare.com"
OUT=/opt/data/quickkitai_mvp/test2.png
pkill -f chromium 2>/dev/null
sleep 2
"$CHROME" --headless=new --no-sandbox --disable-gpu --disable-dev-shm-usage --disable-software-rasterizer --screenshot=$OUT --window-size=1280,800 --virtual-time-budget=8000 "$URL" 2>/tmp/test2.err
echo "EXIT=$?" >> /tmp/test2_status.txt
wc -c $OUT >> /tmp/test2_status.txt 2>/dev/null || echo "NOFILE" >> /tmp/test2_status.txt
echo "=== err ===" >> /tmp/test2_status.txt
tail -3 /tmp/test2.err >> /tmp/test2_status.txt 2>/dev/null
