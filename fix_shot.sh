#!/bin/bash
export DISPLAY=:99
pkill -9 -f "Xvfb :99" 2>/dev/null || true
pkill -9 -f google-chrome 2>/dev/null || true
pkill -9 -f chrome 2>/dev/null || true
sleep 3
Xvfb :99 -screen 0 1366x768x24 > /tmp/xvfb_f.log 2>&1 &
sleep 4
CHROME=/usr/bin/google-chrome-stable
# Use a fresh temp profile to avoid about:blank issue
PROFILE=/tmp/chrome_profile_fix
rm -rf $PROFILE
"$CHROME" --no-sandbox --disable-dev-shm-usage --no-first-run --no-default-browser-check --disable-gpu --user-data-dir=$PROFILE --window-size=1366,768 "https://furnishings-verbal-august-injuries.trycloudflare.com" > /tmp/chrome_f.log 2>&1 &
sleep 20
DISPLAY=:99 xwd -root -silent | convert xwd:- /opt/data/quickkitai_mvp/fix_shot.png >> /tmp/fix_log.txt 2>&1
echo "CAP_DONE" >> /tmp/fix_log.txt
ls -la /opt/data/quickkitai_mvp/fix_shot.png >> /tmp/fix_log.txt 2>/dev/null || echo NOFILE >> /tmp/fix_log.txt
