#!/usr/bin/env bash
set -euo pipefail

# Host webhook start — one-shot fixer
cd /opt/data/quickkitai_mvp

# Kill old webhook on port 9001 if any
fuser -k 9001/tcp 2>/dev/null || true
sleep 1

# Start with venv python so imports work
nohup /opt/data/quickkitai_mvp/.venv/bin/python3 webhook_receiver.py --port 9001 > /tmp/host-webhook.log 2>&1 &
WEBHOOK_PID=$!
echo "Webhook PID: $WEBHOOK_PID"

# Wait for start
sleep 3

# Verify
curl -sS http://localhost:9001/health
echo ''
echo 'Webhook running on port 9001 with /exec endpoint!'
echo 'Logs: tail -f /tmp/host-webhook.log'
