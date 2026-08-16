#!/bin/bash
# Quick tunnel for VNC :6080 (noVNC) - secure HTTPS, no "not secure" warning
pkill -f "cloudflared tunnel.*6080" 2>/dev/null
sleep 2
cloudflared tunnel --url http://localhost:6080 --no-autoupdate > /tmp/vnc_tunnel.log 2>&1 &
echo $! > /tmp/vnc_tunnel.pid
sleep 8
grep -oE "https://[a-z0-9-]+\.trycloudflare\.com" /tmp/vnc_tunnel.log | tail -1 > /tmp/vnc_tunnel_url.txt
cat /tmp/vnc_tunnel_url.txt
echo "VNC_TUNNEL_STARTED"
