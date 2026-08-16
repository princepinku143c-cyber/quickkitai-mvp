#!/bin/bash
# VNC chain launcher (run via pm2 or shell) - restart all components
BASE="/opt/data/quickkitai_mvp/social"
PY="/opt/data/quickkitai_mvp/.venv/bin/python"
WS="/opt/data/quickkitai_mvp/.venv/bin/websockify"
VNC="$BASE/vnc_local"
export LD_LIBRARY_PATH="$VNC/usr/lib/x86_64-linux-gnu"

pkill -9 -f 'Xvfb :99' 2>/dev/null; pkill -9 -f x11vnc 2>/dev/null; pkill -9 -f websockify 2>/dev/null; pkill -9 -f vnc_chrome_launch 2>/dev/null; sleep 2

nohup /usr/bin/Xvfb :99 -screen 0 1280x800x24 -ac >$BASE/vnc_xvfb.log 2>&1 &
sleep 3
nohup env DISPLAY=:99 $PY $BASE/vnc_chrome_launch.py >$BASE/vnc_chrome.log 2>&1 &
sleep 10
nohup $VNC/usr/bin/x11vnc -display :99 -nopw -forever -shared -rfbport 5900 >$BASE/vnc_x11vnc.log 2>&1 &
sleep 3
nohup $WS 6081 --web $VNC/usr/share/novnc 127.0.0.1:5900 >$BASE/vnc_ws.log 2>&1 &
echo "VNC chain started"
