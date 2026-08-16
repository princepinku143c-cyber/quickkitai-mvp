#!/bin/bash
set -e
echo "=== PM2 clean ==="
PM2_HOME=/opt/data/profiles/swarm/home/.pm2 /opt/data/profiles/swarm/home/.npm-global/bin/pm2 delete all 2>/dev/null || true
PM2_HOME=/opt/data/profiles/swarm/home/.pm2 /opt/data/profiles/swarm/home/.npm-global/bin/pm2 save 2>/dev/null || true

echo "=== Kill old ==="
pkill -9 -f 'hermes_cli.main' 2>/dev/null || true
sleep 3

echo "=== Start swarm dashboard ==="
cd /opt/data/profiles/swarm
export HERMES_HOME=/opt/data/profiles/swarm
export HERMES_DASHBOARD_PUBLIC_URL=https://laptop-cdp.quickkitai.com
nohup /opt/hermes/.venv/bin/python3 -m hermes_cli.main -p swarm dashboard --host 0.0.0.0 --port 9119 --no-open --skip-build > /opt/data/quickkitai_mvp/social/dash_swarm.log 2>&1 &
echo "PID: $!"

sleep 15

echo "=== Local status ==="
curl -s http://127.0.0.1:9119/api/status | head -c 150
echo
echo "=== Tunnel status ==="
curl -s -o /dev/null -w 'TUNNEL: %{http_code}' https://laptop-cdp.quickkitai.com/login
echo
echo "=== Done ==="
