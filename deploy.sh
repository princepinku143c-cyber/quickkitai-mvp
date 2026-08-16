#!/bin/bash
# QuickKitAI Deploy Script
# Starts all services: PM2, tunnel, dashboard
# Run after import.sh or on fresh deploy

set -e

echo "=== QuickKitAI Deploy ==="

# 1. PM2 setup
echo "[1/5] PM2 setup..."
export PM2_HOME=/opt/data/profiles/swarm/home/.pm2
PM2_CMD="~/.npm-global/bin/pm2"

# Ensure PM2_HOME exists
mkdir -p "$PM2_HOME"

# Start/restore PM2 processes
if [ -f /opt/data/quickkitai_mvp/pm2.config.js ]; then
  echo "  Using pm2.config.js"
  $PM2_CMD start /opt/data/quickkitai_mvp/pm2.config.js
else
  echo "  No pm2.config.js, restoring from dump..."
  $PM2_CMD resurrect 2>/dev/null || {
    echo "  Starting core processes manually..."
    # dashboard-full
    $PM2_CMD start /opt/data/quickkitai_mvp/run_dashboard.py --name dashboard-full --interpreter /opt/data/quickkitai_mvp/.venv/bin/python 2>/dev/null || true
    # dashboard-react
    $PM2_CMD start npm --name dashboard-react -- run dev --prefix /opt/data/quickkitai_mvp/dashboard-react 2>/dev/null || true
    # agent-manager
    $PM2_CMD start /opt/data/quickkitai_mvp/agent_manager.py --name agent-manager --interpreter /opt/data/quickkitai_mvp/.venv/bin/python 2>/dev/null || true
    # hermes-gateway
    $PM2_CMD start hermes --name hermes-gateway -- gateway start 2>/dev/null || true
  }
fi

$PM2_CMD save
echo "✓ PM2 processes started"

# 2. Cloudflare tunnel
echo "[2/5] Cloudflare tunnel..."
TUNNEL_CONFIG="/opt/data/profiles/swarm/.cloudflared/laptop-cdp-config.yml"
if [ -f "$TUNNEL_CONFIG" ]; then
  # Check if tunnel already running
  if ! pgrep -f "cloudflared tunnel.*laptop-cdp-config" >/dev/null; then
    nohup /opt/data/bin/cloudflared tunnel --config "$TUNNEL_CONFIG" run > /tmp/cloudflared_tunnel.log 2>&1 &
    echo "  Tunnel started (PID: $!)"
  else
    echo "  Tunnel already running"
  fi
else
  echo "  ⚠ Tunnel config not found at $TUNNEL_CONFIG"
fi

# 3. Dashboard health check
echo "[3/5] Dashboard health check..."
sleep 3
for i in {1..10}; do
  if curl -sf --max-time 3 http://localhost:8803/health >/dev/null 2>&1; then
    echo "  ✓ Dashboard API responding"
    break
  fi
  sleep 2
done

# 4. Nginx check
echo "[4/5] Nginx check..."
if systemctl is-active --quiet nginx 2>/dev/null || pgrep nginx >/dev/null; then
  echo "  ✓ Nginx running"
else
  echo "  Starting nginx..."
  nginx 2>/dev/null || echo "  ⚠ nginx start failed (may need root)"
fi

# 5. Watchdog cron
echo "[5/5] Watchdog cron..."
# Verify cron jobs exist
if cronjob list 2>/dev/null | grep -q a803bebc; then
  echo "  ✓ Watchdog cron active (a803bebc)"
else
  echo "  ⚠ Watchdog cron missing — run: cronjob create ..."
fi

echo ""
echo "=== DEPLOY COMPLETE ==="
echo "Check: export PM2_HOME=/opt/data/profiles/swarm/home/.pm2; ~/.npm-global/bin/pm2 list"
echo "Logs: tail -f /tmp/cloudflared_tunnel.log"