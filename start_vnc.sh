#!/bin/bash
pkill -f "x11vnc" 2>/dev/null
pkill -f "websockify" 2>/dev/null
pkill -f "Xvfb :99" 2>/dev/null
sleep 2
Xvfb :99 -screen 0 1366x768x24 > /tmp/xvfb_vnc.log 2>&1 &
sleep 2
x11vnc -display :99 -rfbport 5900 -nopw -forever > /tmp/x11vnc.log 2>&1 &
sleep 2
websockify --web /usr/share/novnc 6080 localhost:5900 > /tmp/websockify.log 2>&1 &
sleep 3
echo "VNC_STACK_STARTED"
ss -tlnp 2>/dev/null | grep -E ":5900|:6080"
