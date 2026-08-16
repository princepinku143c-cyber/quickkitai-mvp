#!/bin/bash
# Restart websockify pointing to novnc-latest, default page = vnc_lite.html (no clipboard crash)
pkill -f "websockify.*6080" 2>/dev/null
sleep 2
cd /opt/data/quickkitai_mvp/novnc-latest
# Make vnc_lite.html the default by symlinking index
ln -sf vnc_lite.html index.html
setsid bash -c "websockify --web /opt/data/quickkitai_mvp/novnc-latest 6080 localhost:5900 > /tmp/websockify3.log 2>&1" > /dev/null 2>&1 &
sleep 4
echo "WS_RESTARTED"
ss -tlnp 2>/dev/null | grep ":6080" || echo NO_6080
