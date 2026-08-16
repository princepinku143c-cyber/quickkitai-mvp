#!/usr/bin/env bash
# =============================================================================
# QuickKitAI — Webhook Receiver Startup Script (tmux)
# Launches the Flask webhook receiver in a tmux session.
#
# Usage:
#   ./start_webhook.sh            — Start the server
#   ./start_webhook.sh status     — Check if running
#   ./start_webhook.sh stop       — Stop the server
#   ./start_webhook.sh restart    — Restart the server
# =============================================================================

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
RECEIVER="$ROOT_DIR/webhook_receiver.py"
LOG_DIR="$ROOT_DIR/logs"
TMUX_SESSION="quickkitai-webhook"
PID_FILE="$ROOT_DIR/.webhook.pid"

mkdir -p "$LOG_DIR"

case "${1:-start}" in
  start)
    # Check if already running
    if tmux has-session -t "$TMUX_SESSION" 2>/dev/null; then
      echo "[✓] Webhook receiver is already running in tmux session '$TMUX_SESSION'"
      echo "    Attach: tmux attach -t $TMUX_SESSION"
      echo "    Logs:   tail -f $LOG_DIR/webhook.log"
      exit 0
    fi

    # Check if port is already in use
    if ss -tlnp | grep -q ':9000 '; then
      echo "[!] Port 9000 is already in use. Stop the existing process first."
      echo "    $0 stop"
      exit 1
    fi

    echo "[*] Starting webhook receiver in tmux session '$TMUX_SESSION'..."
    tmux new-session -d -s "$TMUX_SESSION" -n webhook \
      "cd '$ROOT_DIR' && python3 webhook_receiver.py 2>&1 | tee -a '$LOG_DIR/webhook.log'"

    # Wait a moment and check
    sleep 1.5
    if tmux has-session -t "$TMUX_SESSION" 2>/dev/null; then
      # Save PID from tmux
      tmux list-panes -t "$TMUX_SESSION" -F "#{pane_pid}" > "$PID_FILE" 2>/dev/null || true
      echo "[✓] Webhook receiver started in tmux session '$TMUX_SESSION'"
      echo "    Port:   9000"
      echo "    Attach: tmux attach -t $TMUX_SESSION"
      echo "    Logs:   tail -f $LOG_DIR/webhook.log"
      echo "    Health:  curl http://localhost:9000/health"
    else
      echo "[✗] Failed to start webhook receiver. Check logs:"
      echo "    tail -f $LOG_DIR/webhook.log"
      exit 1
    fi
    ;;

  stop)
    if tmux has-session -t "$TMUX_SESSION" 2>/dev/null; then
      echo "[*] Stopping webhook receiver (tmux session '$TMUX_SESSION')..."
      tmux send-keys -t "$TMUX_SESSION" C-c
      sleep 1
      tmux kill-session -t "$TMUX_SESSION" 2>/dev/null || true
      rm -f "$PID_FILE"
      echo "[✓] Webhook receiver stopped"
    else
      echo "[!] No running webhook receiver found (session '$TMUX_SESSION' does not exist)"
    fi
    ;;

  restart)
    "$0" stop
    sleep 1
    "$0" start
    ;;

  status)
    if tmux has-session -t "$TMUX_SESSION" 2>/dev/null; then
      echo "[✓] Webhook receiver is RUNNING"
      echo "    Session: $TMUX_SESSION"
      if ss -tlnp 2>/dev/null | grep -q ':9000 '; then
        SS_OUTPUT=$(ss -tlnp 2>/dev/null | grep ':9000 ')
        echo "    Port:    9000 — LISTENING ($SS_OUTPUT)"
      else
        echo "    Port:    9000 — NOT LISTENING (starting...)"
      fi
      echo "    Attach:  tmux attach -t $TMUX_SESSION"
      echo "    Logs:    tail -f $LOG_DIR/webhook.log"
    else
      if [ -f "$PID_FILE" ] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
        echo "[!] Process exists but tmux session is gone (stale tmux?)"
        echo "    Stop:  $0 stop"
      else
        echo "[—] Webhook receiver is STOPPED"
        rm -f "$PID_FILE"
      fi
    fi
    ;;

  *)
    echo "Usage: $0 {start|stop|restart|status}"
    exit 1
    ;;
esac
