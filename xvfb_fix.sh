#!/bin/bash
# Web-search-backed fix: headful Chrome in Xvfb + capture Xvfb buffer via xwd
set -e
URL="https://furnishings-verbal-august-injuries.trycloudflare.com"
echo "=== install deps ===" >> /tmp/xvfb_fix.log
apt-get update >/dev/null 2>&1
apt-get install -y x11-apps imagemagick xvfb >> /tmp/xvfb_fix.log 2>&1
echo "DEPS_EXIT=$?" >> /tmp/xvfb_fix.log

echo "=== start Xvfb ===" >> /tmp/xvfb_fix.log
pkill -f "Xvfb :99" 2>/dev/null || true
pkill -f "remote-debugging-port=9222" 2>/dev/null || true
pkill -f google-chrome 2>/dev/null || true
sleep 2
Xvfb :99 -screen 0 1366x768x24 > /tmp/xvfb_run.log 2>&1 &
sleep 3

echo "=== run headful chrome in Xvfb ===" >> /tmp/xvfb_fix.log
export DISPLAY=:99
CHROME=/usr/bin/google-chrome-stable
"$CHROME" --no-sandbox --disable-dev-shm-usage --no-first-run --no-default-browser-check --disable-gpu --window-size=1366,768 "$URL" > /tmp/chrome_xvfb.log 2>&1 &
sleep 25

echo "=== capture Xvfb buffer ===" >> /tmp/xvfb_fix.log
DISPLAY=:99 xwd -root -silent | convert xwd:- /opt/data/quickkitai_mvp/xvfb_shot.png >> /tmp/xvfb_fix.log 2>&1
echo "CAP_EXIT=$?" >> /tmp/xvfb_fix.log
ls -la /opt/data/quickkitai_mvp/xvfb_shot.png >> /tmp/xvfb_fix.log 2>/dev/null || echo "NOFILE" >> /tmp/xvfb_fix.log
