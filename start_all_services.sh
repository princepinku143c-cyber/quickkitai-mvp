#!/usr/bin/env bash
# QuickKitAI — Start all services
# Run: bash start_all_services.sh

DIR="/opt/data/quickkitai_mvp"
VENV="$DIR/.venv/bin/python3"
LOG="$DIR/logs"

mkdir -p "$LOG"

# 1. Kill any existing instances
echo "Stopping old services..."
for pid in $(ps aux | grep -E "(webhook_receiver|localtunnel)" | grep -v grep | awk '{print $2}'); do
  kill -9 "$pid" 2>/dev/null
done
sleep 1

# 2. Start webhook receiver
echo "Starting webhook receiver on port 9000..."
nohup "$VENV" "$DIR/webhook_receiver.py" --port 9000 > "$LOG/receiver.log" 2>&1 &
RECEIVER_PID=$!
echo "  Webhook receiver PID: $RECEIVER_PID"

# 3. Wait for it to start
sleep 2
if ! kill -0 "$RECEIVER_PID" 2>/dev/null; then
  echo "  ERROR: Webhook receiver failed to start!"
  cat "$LOG/receiver.log"
  exit 1
fi

# 4. Start localtunnel
echo "Starting localtunnel to port 9000..."
nohup npx localtunnel --port 9000 > "$LOG/tunnel.log" 2>&1 &
TUNNEL_PID=$!
echo "  Tunnel PID: $TUNNEL_PID"

# 5. Wait for tunnel URL
sleep 3
TUNNEL_URL=$(grep -o 'https://[^ ]*\.loca\.lt' "$LOG/tunnel.log" 2>/dev/null | head -1)
if [ -n "$TUNNEL_URL" ]; then
  echo "  Tunnel URL: $TUNNEL_URL"
else
  echo "  WARNING: Could not detect tunnel URL"
  grep -o 'your url is: [^ ]*' "$LOG/tunnel.log" 2>/dev/null
fi

echo ""
echo "=== Services Running ==="
echo "Webhook Receiver: http://localhost:9000"
echo "Tunnel:           $(grep -o 'https://[^ ]*\.loca\.lt' "$LOG/tunnel.log" 2>/dev/null | head -1 || echo 'starting...')"
echo "Health Check:     http://localhost:9000/health"
echo ""
echo "Logs:"
echo "  Receiver: $LOG/receiver.log"
echo "  Tunnel:   $LOG/tunnel.log"
echo "  Webhook:  $LOG/webhook.log"
