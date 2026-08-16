#!/usr/bin/env python3
"""
QuickKitAI — Twenty CRM Webhook Receiver

Flask-based webhook server that receives Twenty CRM events via POST /webhook/twenty,
validates them with a shared webhook secret, routes events to the kanban dispatcher
script, and logs everything.

Usage:
  python3 webhook_receiver.py
  # Listens on port 9000 by default

Environment variables:
  WEBHOOK_PORT        — Port to listen on (default: 9000)
  WEBHOOK_HOST        — Host to bind to (default: 0.0.0.0)
  WEBHOOK_SECRET      — Shared API key / webhook secret (default: from twenty.yaml)
  WEBHOOK_DEBUG       — Set to 'true' for Flask debug mode
"""

from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
import shlex
from datetime import datetime, timezone
from pathlib import Path

import flask

from agents.approval_system import approval_system

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent
DISPATCHER = ROOT / "kanban_dispatcher.sh"
LOG_DIR = ROOT / "logs"
LOG_FILE = LOG_DIR / "webhook.log"
CONFIG_DIR = ROOT / "config"
TWENTY_CONFIG = CONFIG_DIR / "twenty.yaml"

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
HOST = os.environ.get("WEBHOOK_HOST", "0.0.0.0")
PORT = int(os.environ.get("WEBHOOK_PORT", "9000"))
DEBUG = os.environ.get("WEBHOOK_DEBUG", "").lower() in ("true", "1", "yes")

# Load webhook secret from config or env
WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET", "")
if not WEBHOOK_SECRET and TWENTY_CONFIG.is_file():
    try:
        content = TWENTY_CONFIG.read_text()
        # First try webhook.secret
        for line in content.splitlines():
            ls = line.strip()
            if ls.startswith("secret:"):
                WEBHOOK_SECRET = ls.split(":", 1)[1].strip().strip('"').strip("'")
                break
        # Fall back to api_key
        if not WEBHOOK_SECRET:
            for line in content.splitlines():
                ls = line.strip()
                if ls.startswith("api_key:"):
                    WEBHOOK_SECRET = ls.split(":", 1)[1].strip().strip('"').strip("'")
                    break
    except Exception:
        pass

# ---------------------------------------------------------------------------
# Logging setup
# ---------------------------------------------------------------------------
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(str(LOG_FILE)),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger("webhook_receiver")

# ---------------------------------------------------------------------------
# Flask app
# ---------------------------------------------------------------------------
app = flask.Flask(__name__)


@app.before_request
def log_request():
    """Log every incoming request."""
    if flask.request.path != "/health":
        logger.info(
            "REQUEST: %s %s from %s",
            flask.request.method,
            flask.request.path,
            flask.request.remote_addr,
        )


def validate_webhook_secret() -> bool:
    """Validate the X-Webhook-Secret header matches the configured secret."""
    provided = flask.request.headers.get("X-Webhook-Secret", "")
    if not WEBHOOK_SECRET:
        logger.warning("No webhook secret configured — allowing without validation")
        return True
    if not provided:
        logger.warning("Missing X-Webhook-Secret header")
        return False
    # Constant-time comparison
    if len(provided) != len(WEBHOOK_SECRET):
        return False
    result = 0
    for a, b in zip(provided, WEBHOOK_SECRET):
        result |= ord(a) ^ ord(b)
    return result == 0


def dispatch_to_kanban(event_type: str, record_data: dict) -> dict:
    """Route event via Swarm Coordinator (Level 2+) or fallback to kanban dispatcher."""
    # Try Swarm Coordinator first (Level 2 agent orchestration)
    try:
        sys.path.insert(0, str(ROOT))
        from agents.swarm_coordinator import SwarmCoordinator, register_default_agents
        register_default_agents()
        coordinator = SwarmCoordinator()
        result = coordinator.handle_event(event_type, record_data, source="webhook")
        logger.info(
            "SWARM: event=%s agent=%s status=%s duration=%dms",
            event_type,
            result.get("agent", "?"),
            result.get("status", "?"),
            result.get("duration_ms", 0),
        )
        return {"success": True, "coordinator": result}
    except ImportError as e:
        logger.warning("Swarm Coordinator not available (%s), using kanban dispatcher", e)
    except Exception as e:
        logger.warning("Swarm Coordinator error (%s), falling back to kanban dispatcher", e)

    # Fallback: Call the kanban dispatcher script
    if not DISPATCHER.is_file():
        logger.error("Dispatcher script not found at %s", DISPATCHER)
        return {"success": False, "error": f"Dispatcher not found: {DISPATCHER}"}

    record_json = json.dumps(record_data, separators=(",", ":"))
    try:
        result = subprocess.run(
            ["bash", str(DISPATCHER), event_type, record_json],
            capture_output=True, text=True, timeout=30,
        )
        if result.returncode == 0:
            logger.info("DISPATCH OK: event=%s returncode=%s", event_type, result.returncode)
            return {"success": True, "returncode": result.returncode}
        else:
            logger.error(
                "DISPATCH FAILED: event=%s returncode=%s stderr=%s",
                event_type, result.returncode, result.stderr.strip(),
            )
            return {"success": False, "returncode": result.returncode, "error": result.stderr.strip()}
    except subprocess.TimeoutExpired:
        logger.error("DISPATCH TIMEOUT: event=%s (exceeded 30s)", event_type)
        return {"success": False, "error": "Dispatcher timed out"}
    except FileNotFoundError:
        logger.error("DISPATCH ERROR: bash or dispatcher not found")
        return {"success": False, "error": "Shell or dispatcher not available"}


@app.route("/webhook/twenty", methods=["POST"])
def webhook_twenty():
    """Handle incoming Twenty CRM webhook events."""
    # 1. Validate webhook secret
    if not validate_webhook_secret():
        logger.warning("Unauthorized webhook attempt from %s", flask.request.remote_addr)
        return flask.jsonify({"status": "unauthorized", "error": "Invalid webhook secret"}), 401

    # 2. Parse JSON payload
    try:
        payload = flask.request.get_json(force=True)
    except Exception as exc:
        logger.error("Invalid JSON payload: %s", exc)
        return flask.jsonify({"status": "error", "error": "Invalid JSON"}), 400

    if not payload:
        logger.warning("Empty payload received")
        return flask.jsonify({"status": "error", "error": "Empty payload"}), 400

    # 3. Extract event type (supports multiple key conventions)
    event_type = (
        payload.get("event")
        or payload.get("type")
        or payload.get("event_type")
        or payload.get("action")
        or ""
    )

    if not event_type:
        logger.error("No event type in payload: %s", json.dumps(payload)[:500])
        return flask.jsonify({"status": "error", "error": "Missing event type"}), 400

    # 4. Extract record data
    record_data = payload.get("record") or payload.get("data") or payload

    # 5. Log the event
    logger.info("EVENT: %s record_keys=%s", event_type, list(record_data.keys()) if isinstance(record_data, dict) else "N/A")

    # 6. Dispatch to kanban
    dispatch_result = dispatch_to_kanban(event_type, record_data)

    if not dispatch_result.get("success"):
        logger.warning("DISPATCH PARTIAL: event=%s result=%s", event_type, dispatch_result)
        return flask.jsonify({
            "status": "received_with_warning",
            "event": event_type,
            "dispatch_error": dispatch_result.get("error"),
        }), 200

    # 7. Return success
    logger.info("RESPONSE: event=%s status=received", event_type)
    return flask.jsonify({"status": "received", "event": event_type}), 200


@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint."""
    approval_pending = approval_system.count_pending()
    return flask.jsonify({
        "status": "healthy",
        "service": "webhook-receiver",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "approvals_pending": approval_pending,
    }), 200


@app.route("/approve/<req_id>", methods=["POST", "GET"])
def approve_request(req_id: str):
    """Approve a pending human-in-the-loop request."""
    approver = flask.request.args.get("by", "api")
    notes = flask.request.args.get("notes", "")

    success = approval_system.approve(req_id, approved_by=approver, notes=notes)
    if success:
        req = approval_system.get_status(req_id)
        logger.info("[Webhook] Approved request %s by %s", req_id, approver)
        return flask.jsonify({"status": "approved", "request_id": req_id, "request": req}), 200
    else:
        return flask.jsonify({"status": "error", "error": "Request not found or already decided"}), 404


@app.route("/reject/<req_id>", methods=["POST", "GET"])
def reject_request(req_id: str):
    """Reject a pending human-in-the-loop request."""
    rejector = flask.request.args.get("by", "api")
    reason = flask.request.args.get("reason", "Rejected via API")

    success = approval_system.reject(req_id, rejected_by=rejector, reason=reason)
    if success:
        req = approval_system.get_status(req_id)
        logger.info("[Webhook] Rejected request %s by %s: %s", req_id, rejector, reason)
        return flask.jsonify({"status": "rejected", "request_id": req_id, "request": req}), 200
    else:
        return flask.jsonify({"status": "error", "error": "Request not found or already decided"}), 404


@app.route("/approvals/pending", methods=["GET"])
def list_pending():
    """List all pending approval requests."""
    pending = approval_system.health()
    return flask.jsonify(pending), 200


@app.route("/exec", methods=["POST"])
def exec_command():
    """Execute a Docker/system command via webhook (X-Webhook-Secret required).

    Request body: {"command": "docker compose up -d prometheus grafana"}
    Returns: {"success": true, "output": "...", "exit_code": 0}
    """
    if not validate_webhook_secret():
        return flask.jsonify({"status": "unauthorized", "error": "Invalid webhook secret"}), 401

    data = flask.request.get_json(force=True)
    if not data or "command" not in data:
        return flask.jsonify({"status": "error", "error": "Missing 'command' field"}), 400

    cmd = data["command"].strip()
    cwd = data.get("cwd", str(ROOT))
    timeout = min(int(data.get("timeout", 120)), 300)

    logger.info("EXEC: cmd=%s cwd=%s", cmd[:200], cwd)

    try:
        result = subprocess.run(
            ["bash", "-c", cmd],
            capture_output=True, text=True, timeout=timeout,
            cwd=cwd,
        )
        output = result.stdout + result.stderr
        logger.info("EXEC DONE: exit=%d output_len=%d", result.returncode, len(output))
        return flask.jsonify({
            "success": result.returncode == 0,
            "output": output[-5000:],  # last 5K chars
            "exit_code": result.returncode,
        }), 200
    except subprocess.TimeoutExpired:
        logger.error("EXEC TIMEOUT: cmd=%s", cmd[:200])
        return flask.jsonify({"success": False, "error": "Command timed out", "exit_code": -1}), 408
    except Exception as e:
        logger.error("EXEC ERROR: %s", e)
        return flask.jsonify({"success": False, "error": str(e), "exit_code": -1}), 500


@app.route("/", methods=["GET"])
def index():
    """Root — show status."""
    return flask.jsonify({
        "service": "QuickKitAI Twenty CRM Webhook Receiver",
        "version": "1.0.0",
        "endpoints": {
            "POST /webhook/twenty": "Receive Twenty CRM webhook events",
            "POST /exec": "Execute shell/Docker command (requires X-Webhook-Secret)",
            "GET /health": "Health check (includes approvals_pending)",
            "POST/GET /approve/<req_id>": "Approve a pending request (?by=name)",
            "POST/GET /reject/<req_id>": "Reject a pending request (?reason=...)",
            "GET /approvals/pending": "List pending approval requests",
            "GET /": "This status page",
        },
        "webhook_secret_configured": bool(WEBHOOK_SECRET),
        "approvals_pending": approval_system.count_pending(),
    }), 200


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    # Parse CLI args (override env vars)
    import argparse
    parser = argparse.ArgumentParser(description="QuickKitAI Webhook Receiver")
    parser.add_argument("--port", type=int, default=None, help="Port to listen on (env: WEBHOOK_PORT)")
    parser.add_argument("--host", type=str, default=None, help="Host to bind to (env: WEBHOOK_HOST)")
    parser.add_argument("--debug", action="store_true", default=None, help="Enable Flask debug mode")
    args = parser.parse_args()

    # CLI args override env vars
    final_host = args.host or HOST
    final_port = args.port or PORT
    final_debug = args.debug if args.debug is not None else DEBUG

    logger.info("=" * 60)
    logger.info("QuickKitAI Webhook Receiver starting up")
    logger.info("Host: %s  Port: %d", final_host, final_port)
    logger.info("Dispatcher: %s", DISPATCHER)
    logger.info("Log file: %s", LOG_FILE.resolve())
    logger.info("Webhook secret configured: %s", bool(WEBHOOK_SECRET))
    logger.info("=" * 60)
    app.run(host=final_host, port=final_port, debug=final_debug)


if __name__ == "__main__":
    main()
