#!/usr/bin/env python3
"""QuickKitAI read-only MCP bridge.

Transports:
  * stdio (default): one JSON-RPC request per line, suitable for a local MCP
    launcher.
  * HTTP (``--http``): local JSON-RPC endpoint at ``/mcp`` and a health check
    at ``/health``.  HTTP requires ``QUICKKITAI_MCP_TOKEN`` and binds to
    loopback by default.

This module deliberately has no root-webhook, shell, write-CRM, or secret
inspection capability.  CRM reads use the existing TwentyClient credentials
without returning them to callers.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import urllib.error
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parent
MAX_LIMIT = 50
SAFE_FIELDS = {
    "id", "name", "firstName", "lastName", "email", "phone", "companyName",
    "company", "domainName", "status", "source", "createdAt", "updatedAt",
    "title", "description", "city", "country",
}


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _safe_record(record: Any) -> dict[str, Any]:
    if not isinstance(record, dict):
        return {"value": str(record)[:500]}
    return {key: value for key, value in record.items() if key in SAFE_FIELDS}


def _limit(value: Any, default: int = 10) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        parsed = default
    return max(1, min(parsed, MAX_LIMIT))


def _agent_health() -> dict[str, Any]:
    """Read runtime manager state, with a persisted read-only fallback."""
    manager_url = os.environ.get("AGENT_MANAGER_URL", "http://127.0.0.1:8087").rstrip("/")
    try:
        with urllib.request.urlopen(f"{manager_url}/api/agents", timeout=2) as response:
            payload = json.loads(response.read().decode())
        agents = payload.get("agents", {}) if isinstance(payload, dict) else {}
        if isinstance(agents, dict):
            summary = {
                "total": len(agents),
                "running": sum(1 for a in agents.values() if a.get("status") == "running"),
                "error": sum(1 for a in agents.values() if a.get("status") == "error"),
            }
            return {"summary": summary, "agents": agents, "source": "agent_manager"}
    except (OSError, urllib.error.URLError, ValueError):
        pass
    path = ROOT / "data" / "agent_registry.json"
    try:
        data = json.loads(path.read_text())
        agents = data.get("agents", {})
        summary = {
            "total": len(agents),
            "idle": sum(1 for a in agents.values() if a.get("status") == "idle"),
            "busy": sum(1 for a in agents.values() if a.get("status") == "busy"),
            "error": sum(1 for a in agents.values() if a.get("status") == "error"),
        }
        return {"summary": summary, "agents": {
            name: {k: a.get(k) for k in ("status", "load", "max_concurrent", "total_tasks", "successful_tasks", "failed_tasks", "last_heartbeat")}
            for name, a in agents.items()
        }, "source": "persisted_registry"}
    except (OSError, ValueError) as exc:
        return {"summary": {"total": 0}, "agents": {}, "error": str(exc)[:200]}


def _service_health() -> dict[str, Any]:
    services = {
        "agent_manager": os.environ.get("AGENT_MANAGER_HEALTH_URL", "http://127.0.0.1:8087/health"),
        "dashboard": os.environ.get("DASHBOARD_HEALTH_URL", "http://127.0.0.1:8803/health"),
    }
    result: dict[str, Any] = {}
    for name, url in services.items():
        try:
            with urllib.request.urlopen(url, timeout=2) as response:
                result[name] = {"ok": 200 <= response.status < 300, "status": response.status}
        except (OSError, urllib.error.URLError) as exc:
            result[name] = {"ok": False, "error": str(exc)[:120]}
    return result


def _crm() -> Any:
    # Lazy import keeps health/stdio protocol usable when optional app imports
    # are unavailable, while preserving the existing CRM auth/config path.
    from agents.twenty_client import TwentyClient
    return TwentyClient()


def _search_leads(query: str, limit: int) -> dict[str, Any]:
    needle = (query or "").strip().lower()
    if len(needle) > 120:
        raise ValueError("query must be at most 120 characters")
    records = _crm().get_leads(limit=MAX_LIMIT)
    matches = []
    for record in records:
        text = " ".join(str(record.get(field, "")) for field in ("name", "firstName", "lastName", "email", "companyName", "company", "phone", "status"))
        if not needle or needle in text.lower():
            matches.append(_safe_record(record))
        if len(matches) >= limit:
            break
    return {"count": len(matches), "leads": matches}


def _get_lead(lead_id: str) -> dict[str, Any]:
    if not isinstance(lead_id, str) or not lead_id.strip() or len(lead_id) > 120:
        raise ValueError("lead_id is required and must be at most 120 characters")
    record = _crm().get_lead(lead_id.strip())
    return {"lead": _safe_record(record) if record else None}


def call_tool(name: str, arguments: dict[str, Any]) -> Any:
    if name == "get_agent_health":
        return _agent_health()
    if name == "get_system_status":
        return {"timestamp": datetime.now(timezone.utc).isoformat(), "services": _service_health(), "agents": _agent_health()["summary"]}
    if name == "search_leads":
        return _search_leads(str(arguments.get("query", "")), _limit(arguments.get("limit")))
    if name == "get_lead":
        return _get_lead(arguments.get("lead_id", ""))
    raise ValueError(f"unknown tool: {name}")


TOOLS = [
    {"name": "get_agent_health", "description": "Read-only health and workload summary for registered QuickKitAI agents.", "inputSchema": {"type": "object", "properties": {}}},
    {"name": "get_system_status", "description": "Read-only local service health for QuickKitAI agent manager and dashboard.", "inputSchema": {"type": "object", "properties": {}}},
    {"name": "search_leads", "description": "Read-only search of CRM leads by name, email, company, phone, or status.", "inputSchema": {"type": "object", "properties": {"query": {"type": "string", "maxLength": 120}, "limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 10}}}},
    {"name": "get_lead", "description": "Read-only lookup of one CRM lead by ID.", "inputSchema": {"type": "object", "required": ["lead_id"], "properties": {"lead_id": {"type": "string", "maxLength": 120}}}},
]


def rpc(request: dict[str, Any]) -> dict[str, Any] | None:
    method = request.get("method")
    request_id = request.get("id")
    if method == "notifications/initialized":
        return None
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": request_id, "result": {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "quickkitai-readonly", "version": "1.0.0"}}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": request_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = request.get("params") or {}
        try:
            result = call_tool(params.get("name", ""), params.get("arguments") or {})
            content = [{"type": "text", "text": _json(result)}]
            return {"jsonrpc": "2.0", "id": request_id, "result": {"content": content, "isError": False}}
        except Exception as exc:
            return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32000, "message": str(exc)[:200]}}
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": "method not found"}}


def run_stdio() -> None:
    for line in sys.stdin:
        try:
            request = json.loads(line)
            response = rpc(request)
            if response is not None:
                sys.stdout.write(_json(response) + "\n")
                sys.stdout.flush()
        except (ValueError, TypeError) as exc:
            sys.stdout.write(_json({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)[:200]}}) + "\n")
            sys.stdout.flush()


class MCPHandler(BaseHTTPRequestHandler):
    server_version = "QuickKitAI-MCP/1.0"
    def _authorized(self) -> bool:
        expected = os.environ.get("QUICKKITAI_MCP_TOKEN", "")
        supplied = self.headers.get("Authorization", "")
        return bool(expected) and supplied == f"Bearer {expected}"
    def do_GET(self) -> None:
        if self.path == "/health":
            body = _json({"ok": True, "service": "quickkitai-readonly-mcp"}).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body); return
        self.send_error(404)
    def do_POST(self) -> None:
        if self.path != "/mcp" or not self._authorized():
            self.send_error(401 if self.path == "/mcp" else 404); return
        try:
            length = min(int(self.headers.get("Content-Length", "0")), 1_000_000)
            response = rpc(json.loads(self.rfile.read(length)))
            if response is None:
                self.send_response(202); self.end_headers(); return
            body = _json(response).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        except Exception as exc:
            self.send_error(400, str(exc)[:120])
    def log_message(self, format: str, *args: Any) -> None:
        return


def run_http(host: str, port: int) -> None:
    if not os.environ.get("QUICKKITAI_MCP_TOKEN"):
        raise RuntimeError("QUICKKITAI_MCP_TOKEN is required for HTTP transport")
    ThreadingHTTPServer((host, port), MCPHandler).serve_forever()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--http", action="store_true", help="serve authenticated HTTP MCP endpoint instead of stdio")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8787)
    args = parser.parse_args()
    run_http(args.host, args.port) if args.http else run_stdio()


if __name__ == "__main__":
    main()
