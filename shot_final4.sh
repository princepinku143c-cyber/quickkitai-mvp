#!/bin/bash
HS=/root/.cache/ms-playwright/chromium_headless_shell-1234/chrome-headless-shell-linux64/chrome-headless-shell
URL="https://furnishings-verbal-august-injuries.trycloudflare.com"
OUT=/opt/data/quickkitai_mvp/final4.png
pkill -f chrome-headless-shell 2>/dev/null
sleep 2
"$HS" --no-sandbox --disable-gpu --use-gl=swiftshader --hide-scrollbars --user-data-dir=/tmp/hs_final --screenshot=$OUT --window-size=1280,800 --virtual-time-budget=10000 "$URL" 2>/tmp/final4.err
echo "EXIT=$?" >> /tmp/final4_status.txt
wc -c $OUT >> /tmp/final4_status.txt 2>/dev/null || echo "NOFILE" >> /tmp/final4_status.txt
