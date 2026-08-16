#!/bin/bash
# VNC chain watchdog - checks every check every, restarts if down
BASE="/opt/data/quickkitai_mvp/social"
VNC="$BASE/vnc_local"
PY="/opt/data/quickkitai_mvp/.venv/bin/python"
WS="/opt/data/quickkitai_mvp/.venv/bin/websockify"
LOG="$BASE/vnc_watchdog.log"

need_restart=0
pgrep -f "Xvfb :99" >/dev/null || need_restart=1
pgrep -f "vnc_chrome_launch" >/dev/null || need_restart=1
pgrep -f "x11vnc -display :99" >/dev/null || need_restart=1
pgrep -f "websockify 6081" >/dev/null || need_restart=1

if [ $need_restart -eq 1 ]; then
  echo "[$(date)] chain down - restarting" >> "$LOG"
  pkill -9 -f "Xvfb :99"; pkill -9 -f vnc_chrome_launch; pkill -9 -f "x11vnc -display"; pkill -9 -f "websockify 6081"
  sleep 2
  export LD_LIBRARY_PATH="$VNC/usr/lib/x86_64-linux-gnu"
  /usr/bin/Xvfb :99 -screen 0 1280x800x24 -ac >"$BASE/vnc_xvfb.log" 2>&1 &
  sleep 3
  DISPLAY=:99 "$PY" "$BASE/vnc_chrome_launch.py" >"$BASE/vnc_chrome.log" 2>&1 &
  sleep 10
  "$VNC/usr/bin/x11vnc" -display :99 -nopw -forever -shared -rfbport 5900 >"$BASE/vnc_x11vnc.log" 2>&1 &
  sleep 3
  "$WS" 6081 --web "$VNC/usr/share/novnc" 127.0.0.1:5900 >"$BASE/vnc_ws.log" 2>&1 &
  echo "  restarted OK" >> "$LOG"
else
  echo "[$(date)] all ok" >> "$LOG"
fi