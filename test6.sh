#!/bin/bash
HS=/root/.cache/ms-playwright/chromium_headless_shell-1234/chrome-headless-shell-linux64/chrome-headless-shell
URL="https://furnishings-verbal-august-injuries.trycloudflare.com"
OUT=/opt/data/quickkitai_mvp/test6.png
pkill -f chrome-headless-shell 2>/dev/null
sleep 2
"$HS" --no-sandbox --use-angle=swiftshader --user-data-dir=/tmp/hs6 --screenshot=$OUT --window-size=1280,800 --virtual-time-budget=10000 "$URL" 2>/tmp/test6.err
echo "EXIT=$?" >> /tmp/test6_status.txt
wc -c $OUT >> /tmp/test6_status.txt 2>/dev/null || echo "NOFILE" >> /tmp/test6_status.txt
