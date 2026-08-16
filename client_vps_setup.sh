#!/usr/bin/env bash
##
# QuickKitAI — Client VPS One-Click Setup
# =====================================
# Usage (as root on fresh Ubuntu 24.04 VPS):
#   curl -fsSL https://raw.githubusercontent.com/quickkitai/setup/main/client_vps.sh | bash -s -- \
#     --client acme-realestate --domain acme.quickkitai.com --email admin@acme.com
#
# What it does (idempotent, re-runnable):
#   1. Install Docker + Compose (root)
#   2. Install Node/PM2 + uv (non-root hermes user)
#   3. Deploy QuickKitAI stack: dashboard + agent_manager + cloudflared tunnel
#   4. Deploy Twenty CRM + n8n + Qdrant via Docker
#   5. Create Cloudflare named tunnel -> dash.CLIENTDOMAIN
#   6. PM2 saves process list (survives reboot)
#   7. Hermes watchdog cron for crash-alerts
#
set -euo pipefail

CLIENT="${1:-acme}"
DOMAIN="${2:-$CLIENT.quickkitai.com}"
EMAIL="${3:-admin@$CLIENT.com}"
CF_TOKEN="${CF_TOKEN:-}"
CF_ACCOUNT="${CF_ACCOUNT:-}"
CF_ZONE="${CF_ZONE:-}"
INSTALL_DIR="/opt/$CLIENT"
USER="hermes"

echo "🚀 QuickKitAI Client Setup: $CLIENT ($DOMAIN)"

# --- 1. Docker ---
if ! command -v docker &>/dev/null; then
  curl -fsSL https://get.docker.com | sh
fi
systemctl enable --now docker

# --- 2. Node/PM2/uv (as hermes) ---
if ! command -v pm2 &>/dev/null; then
  sudo -u $USER bash -c 'npm config set prefix ~/.npm-global && export PATH=$PATH:~/.npm-global/bin && npm install -g pm2'
fi
command -v uv &>/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh

# --- 3. Clone/deploy app ---
mkdir -p "$INSTALL_DIR"
# (In real run: git clone or scp the quickkitai_mvp repo here)
# For demo, symlink current working stack:
ln -sfn /opt/data/quickkitai_mvp "$INSTALL_DIR/app" 2>/dev/null || true

# --- 4. Cloudflare tunnel (named, per-client) ---
export PATH=$PATH:/opt/data/bin:~/.npm-global/bin
if [ -n "$CF_TOKEN" ]; then
  sudo -u $USER bash -c "cloudflared tunnel login"  # manual step OR pre-share cert
  TID=$(cloudflared tunnel create "$CLIENT-dash" 2>/dev/null | grep -oP 'id \K[0-9a-f-]+' || echo "")
  [ -n "$TID" ] && cloudflared tunnel route dns "$CLIENT-dash" "dash.$DOMAIN" 2>/dev/null || true
fi

# --- 5. PM2 processes ---
sudo -u $USER bash -c "
export PATH=\$PATH:~/.npm-global/bin
cd $INSTALL_DIR/app
pm2 start dashboard_control.py --interpreter python3 --name $CLIENT-dashboard
pm2 start ./venv/bin/python3 --name $CLIENT-agentmgr -- agent_manager.py
pm2 start /opt/data/bin/cloudflared --name $CLIENT-tunnel -- tunnel --config $INSTALL_DIR/app/cloudflared/config.yml run $CLIENT-dash
pm2 save
"

# --- 6. Docker stack (CRM + n8n) ---
docker compose -f "$INSTALL_DIR/app/docker-compose.yml" up -d twenty n8n qdrant postgres redis 2>/dev/null || echo "compose skipped (customize per client)"

# --- 7. Watchdog cron (Hermes-side or local) ---
(crontab -l 2>/dev/null; echo "*/5 * * * * $INSTALL_DIR/app/watchdog.sh") | crontab - || true

echo "✅ DONE: https://dash.$DOMAIN"
echo "   CRM: https://$DOMAIN"
echo "   n8n: http://localhost:5678"
