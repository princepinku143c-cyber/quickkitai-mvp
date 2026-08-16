#!/bin/bash
CHROME=/usr/bin/chromium-browser
URL="https://furnishings-verbal-august-injuries.trycloudflare.com"
OUT=/opt/data/quickkitai_mvp/test1.png
pkill -f chromium 2>/dev/null
sleep 2
"$CHROME" --headless --no-sandbox --disable-gpu --disable-dev-shm-usage --screenshot=$OUT --window-size=1280,800 --virtual-time-budget=8000 "$URL" 2>/tmp/test1.err
echo "EXIT=$?" >> /tmp/test1_status.txt
wc -c $OUT >> /tmp/test1_status.txt 2>/dev/null || echo "NOFILE" >> /tmp/test1_status.txt
