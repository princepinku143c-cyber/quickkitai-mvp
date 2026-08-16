#!/usr/bin/env python3
"""QuickKitAI Stability Watchdog — checks service health, watches dashboard/cloudflare tunnel,
auto-restarts failed services, and records state. No-shell-injection checks only."""

import json
import os
import subprocess
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = Path("/opt/data/quickkitai_mvp")
STATE_FILE = BASE / "watchdog_state.json"
LOG_FILE = BASE / "watchdog.log"

WEBHOOK_URL = "http://172.17.0.1:9001/exec"
COMPOSE = "docker compose -f /opt/data/quickkitai_mvp/docker-compose.yml"

def wh_run(cmd, timeout=25):
    """Run command on the host via webhook (works when docker.sock is not mounted)."""
    try:
        data = json.dumps({"command": cmd}).encode()
        req = urllib.request.Request(
            WEBHOOK_URL,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout) as r:
            resp = json.loads(r.read().decode())
        return subprocess.CompletedProcess(
            cmd,
            resp.get("exit_code", 1),
            resp.get("output", ""),
            "",
        )
    except Exception as e:
        return subprocess.CompletedProcess(cmd, 1, "", str(e))

TUNNEL_PATTERNS = [
    "cloudflared tunnel --url http://localhost:3001 --no-autoupdate",
    "cloudflared tunnel --url http://localhost:3001",
]
DASHBOARD_PORT = 8800
DASHBOARD_URL = f"http://localhost:{DASHBOARD_PORT}/api/status"
TWENTY_HEALTH = "http://localhost:3001/healthz"
N8N_HEALTH = "http://localhost:5678/healthz"
QDRANT_HEALTH = "http://localhost:6333/healthz"


def log(msg):
    line = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    try:
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass
    print(line, flush=True)


def run(cmd, timeout=25, check=False):
    try:
        r = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if check and r.returncode != 0:
            raise RuntimeError(f"Command failed: {cmd}\nstdout={r.stdout}\nstderr={r.stderr}")
        return r
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(cmd, timeout, "", "timeout")
    except Exception as e:
        return subprocess.CompletedProcess(cmd, 1, "", str(e))


def http_status(url, timeout=8):
    try:
        r = wh_run(f"curl -s -o /dev/null -w '%{{http_code}}' --max-time {timeout} '{url}'", timeout=timeout+2)
        code = (r.stdout or "").strip()
        return int(code) if code.isdigit() else None
    except Exception:
        return None


def docker_ps_service(service):
    # Use docker ps directly via webhook (more reliable than compose ps)
    # Convert hyphens to underscores for container names
    container_name = f"quickkitai_{service}".replace("-", "_")
    search_name = service.replace("-", "_")
    r = wh_run(f"docker ps --filter name={container_name} --format '{{{{.Names}}}}\\t{{{{.Status}}}}\\t{{{{.Ports}}}}'", timeout=15)
    text = r.stdout or ""
    for line in text.splitlines():
        parts = line.strip().split("\t")
        name = parts[0] if parts else ""
        status = parts[1] if len(parts) > 1 else ""
        if search_name in name:
            health = "healthy" if "(healthy)" in status else ""
            return status, health
    return "missing", ""


def kill_matching(patterns):
    found = []
    for pat in patterns:
        r = run(f"pkill -f '{pat}'")
        if r.returncode == 0:
            found.append(pat)
    return found


def ensure_tunnel():
    matches = []
    for pat in TUNNEL_PATTERNS:
        r = wh_run(f"pgrep -f '{pat}' >/dev/null 2>&1 && echo 1 || echo 0", timeout=10)
        if (r.stdout or "").strip() == "1":
            matches.append(pat)
    if matches:
        return True
    log("[tunnel] missing, restarting")
    nohup = BASE / "logs" / "cloudflared_twenty.log"
    nohup.parent.mkdir(parents=True, exist_ok=True)
    cmd = (
        f"nohup cloudflared tunnel --url http://localhost:3001 --no-autoupdate "
        f"> {nohup} 2>&1 &"
    )
    wh_run(cmd, timeout=5)
    time.sleep(4)
    return False


def ensure_dashboard():
    status = http_status(DASHBOARD_URL)
    if status == 200:
        return True
    log(f"[dashboard] unhealthy http={status}, restarting")
    wh_run("pkill -f 'python3 dashboard_control.py' || true", timeout=5)
    time.sleep(1)
    script = BASE / "dashboard_control.py"
    if not script.exists():
        return False
    wh_run(f"cd {str(BASE)} && nohup python3 dashboard_control.py >/dev/null 2>&1 &", timeout=5)
    time.sleep(3)
    status = http_status(DASHBOARD_URL)
    return status == 200


def ensure_service(name, health_url=None, restart_cmd=None):
    state, health = docker_ps_service(name)
    if state.startswith("Up") and (not health_url or http_status(health_url) == 200):
        return True
    log(f"[service] {name} state={state} health={health}, restarting")
    wh_run(f"docker restart quickkitai_{name}", timeout=60)
    time.sleep(8)
    state, health = docker_ps_service(name)
    if not state.startswith("Up"):
        return False
    if health_url and http_status(health_url) != 200:
        return False
    return True


def save_state(state):
    try:
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = str(STATE_FILE) + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2)
        os.replace(tmp, STATE_FILE)
    except Exception as e:
        log(f"[state] save failed: {e}")


def watchdog():
    started = datetime.now(timezone.utc).isoformat()
    log("==== watchdog run started ====")
    results = {
        "started_at": started,
        "finished_at": None,
        "cloudflared_tunnel": "ok",
        "dashboard": "ok",
        "services": {},
        "restart_ok": True,
        "actions": [],
    }

    if not ensure_tunnel():
        results["cloudflared_tunnel"] = "restarted"
        results["actions"].append("restart_cloudflared")
        results["restart_ok"] = False
    else:
        results["cloudflared_tunnel"] = "ok"

    if not ensure_dashboard():
        results["dashboard"] = "restarted"
        results["actions"].append("restart_dashboard")
        results["restart_ok"] = False
    else:
        results["dashboard"] = "ok"

    svcs = [
        ("postgres", None, None),
        ("redis", None, None),
        ("n8n", N8N_HEALTH, f"{COMPOSE} restart n8n"),
        ("qdrant", QDRANT_HEALTH, f"{COMPOSE} restart qdrant"),
        ("twenty", TWENTY_HEALTH, f"{COMPOSE} restart twenty"),
        ("twenty-db", None, f"{COMPOSE} restart twenty-db"),
    ]
    for name, health_url, restart_cmd in svcs:
        ok = ensure_service(name, health_url, restart_cmd)
        results["services"][name] = "ok" if ok else "restart_failed"
        if not ok:
            results["restart_ok"] = False
            results["actions"].append(f"restart:{name}")

    # Safe config sync without passengers breaking listening sockets.
    for file_name in ["docker-compose.yml", ".env", "dashboard_control.py"]:
        p = BASE / file_name
        if p.exists():
            try:
                text = p.read_text(encoding="utf-8")
                if "localhost:8801" in text:
                    p.write_text(text.replace("localhost:8801", f"localhost:{DASHBOARD_PORT}"), encoding="utf-8")
                    results.setdefault("config_hacks", []).append(f"{file_name}:8801->{DASHBOARD_PORT}")
            except Exception:
                pass

    results["finished_at"] = datetime.now(timezone.utc).isoformat()
    save_state(results)
    log(f"watchdog completed actions={results['actions']} restart_ok={results['restart_ok']}")
    return results


if __name__ == "__main__":
    watchdog()
