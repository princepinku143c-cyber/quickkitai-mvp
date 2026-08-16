#!/bin/bash
pkill -f "websockify.*6080" 2>/dev/null
sleep 2
setsid bash -c "websockify --web /opt/data/quickkitai_mvp/novnc-latest 6080 localhost:5900 > /tmp/websockify2.log 2>&1" > /dev/null 2>&1 &
sleep 4
echo "VNC_WEBSOCKIFY_RESTARTED"
ss -tlnp 2>/dev/null | grep ":6080" || echo NO_6080
