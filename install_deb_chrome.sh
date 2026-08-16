#!/bin/bash
# Install google-chrome-stable .deb (not snap) + test screenshot
cd /tmp
echo "=== download ===" >> /tmp/deb_chrome.log
wget -q https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb -O /tmp/gc.deb >> /tmp/deb_chrome.log 2>&1
echo "DL_EXIT=$?" >> /tmp/deb_chrome.log
ls -la /tmp/gc.deb >> /tmp/deb_chrome.log 2>&1
echo "=== install ===" >> /tmp/deb_chrome.log
apt-get install -y /tmp/gc.deb >> /tmp/deb_chrome.log 2>&1
echo "INSTALL_EXIT=$?" >> /tmp/deb_chrome.log
which google-chrome-stable >> /tmp/deb_chrome.log 2>&1 || echo "NO_BIN" >> /tmp/deb_chrome.log

# Test screenshot with .deb chrome
CHROME=/usr/bin/google-chrome-stable
URL="https://furnishings-verbal-august-injuries.trycloudflare.com"
OUT=/opt/data/quickkitai_mvp/deb_test.png
pkill -f google-chrome 2>/dev/null
sleep 2
"$CHROME" --headless --no-sandbox --disable-dev-shm-usage --use-angle=swiftshader --screenshot=$OUT --window-size=1280,800 --virtual-time-budget=8000 "$URL" 2>/tmp/deb_test.err
echo "SHOT_EXIT=$?" >> /tmp/deb_chrome.log
wc -c $OUT >> /tmp/deb_chrome.log 2>/dev/null || echo "NOFILE" >> /tmp/deb_chrome.log
