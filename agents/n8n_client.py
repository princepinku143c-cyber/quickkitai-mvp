"""n8n workflow client for QuickKitAI real-estate agency."""

from __future__ import annotations

import json
import logging
import os
import urllib.error
import urllib.parse
import urllib.request
import ssl
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger("n8n_client")

N8N_BASE_URL = os.environ.get("N8N_BASE_URL", "http://127.0.0.1:5678").rstrip("/")
N8N_API_KEY = os.environ.get("N8N_API_KEY", "")


@dataclass
class WorkflowExecution:
    execution_id: str
    workflow_id: str
    status: str
    started_at: str
    finished_at: str = ""
    data: dict[str, Any] | None = None


class N8NClient:
    """Client for the n8n workflow engine REST API."""

    def __init__(
        self,
        base_url: str = N8N_BASE_URL,
        api_key: str = N8N_API_KEY,
        verify_ssl: bool = True,
    ):
        self.base_url = (base_url or "").rstrip("/")
        self.api_key = api_key
        self._ctx = ssl.create_default_context()
        if not verify_ssl:
            self._ctx.check_hostname = False
            self._ctx.verify_mode = ssl.CERT_NONE

    @property
    def configured(self) -> bool:
        return bool(self.base_url and self.api_key)

    @property
    def mode(self) -> str:
        if self.configured:
            return "live"
        return "dry_run"

    def _headers(self) -> dict[str, str]:
        return {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "X-N8N-API-KEY": self.api_key,
        }

    def _request(self, method: str, path: str, payload: dict | None = None) -> dict[str, Any]:
        if not self.configured:
            return self._dry_run(method, path, payload)
        url = f"{self.base_url}{path}"
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode() if payload is not None else None,
            headers=self._headers(),
            method=method,
        )
        try:
            with urllib.request.urlopen(req, timeout=15, context=self._ctx) as r:
                raw = r.read().decode("utf-8", errors="replace")
                return {"ok": True, "status": r.status, "data": json.loads(raw) if raw else {}}
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace") if e.fp else ""
            logger.warning("n8n HTTP %s %s → %s: %s", method, path, e.code, body[:200])
            return {"ok": False, "status": e.code, "error": body[:500]}
        except Exception as e:
            logger.warning("n8n request failed %s %s → %s", method, path, e)
            return {"ok": False, "status": 0, "error": str(e)[:500]}

    def _dry_run(self, method: str, path: str, payload: dict | None) -> dict[str, Any]:
        logger.info("[n8n][DRY-RUN] %s %s payload=%s", method, path, payload)
        return {
            "ok": True,
            "status": 200,
            "dry_run": True,
            "data": {
                "id": f"dry_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}",
                "method": method,
                "path": path,
            },
        }

    def health(self) -> dict[str, Any]:
        return self._request("GET", "/api/v1/health")

    def list_workflows(self, *, active_only: bool = False, limit: int = 50) -> dict[str, Any]:
        q = f"?limit={limit}"
        if active_only:
            q += "&active=true"
        return self._request("GET", f"/api/v1/workflows{q}")

    def get_workflow(self, workflow_id: str) -> dict[str, Any]:
        return self._request("GET", f"/api/v1/workflows/{workflow_id}")

    def create_workflow(self, name: str, nodes: list[dict], connections: dict | None = None) -> dict[str, Any]:
        return self._request("POST", "/api/v1/workflows", {
            "name": name,
            "nodes": nodes or [],
            "connections": connections or {},
        })

    def update_workflow(self, workflow_id: str, nodes: list[dict], connections: dict | None = None) -> dict[str, Any]:
        return self._request("PUT", f"/api/v1/workflows/{workflow_id}", {
            "nodes": nodes or [],
            "connections": connections or {},
        })

    def activate_workflow(self, workflow_id: str, active: bool = True) -> dict[str, Any]:
        return self._request("PATCH", f"/api/v1/workflows/{workflow_id}", {"active": active})

    def delete_workflow(self, workflow_id: str) -> dict[str, Any]:
        return self._request("DELETE", f"/api/v1/workflows/{workflow_id}")

    def execute_workflow(self, workflow_id: str, data: dict | None = None) -> dict[str, Any]:
        return self._request("POST", f"/api/v1/workflows/{workflow_id}/execute", data or {})

    def list_executions(self, *, workflow_id: str | None = None, limit: int = 20, status: str | None = None) -> dict[str, Any]:
        q = f"?limit={limit}"
        if workflow_id:
            q += f"&filter[workflowId]={urllib.parse.quote(workflow_id)}"
        if status:
            q += f"&filter[status]={status}"
        return self._request("GET", f"/api/v1/executions{q}")

    def get_execution(self, execution_id: str) -> dict[str, Any]:
        return self._request("GET", f"/api/v1/executions/{execution_id}")

    def delete_execution(self, execution_id: str) -> dict[str, Any]:
        return self._request("DELETE", f"/api/v1/executions/{execution_id}")

    def trigger_webhook(self, webhook_path: str, data: dict | None = None, method: str = "POST") -> dict[str, Any]:
        """Trigger an n8n workflow via its webhook URL."""
        if not self.configured:
            return self._dry_run(method, f"/webhook/{webhook_path}", data)
        webhook_url = f"{self.base_url}/webhook/{webhook_path.lstrip('/')}"
        req = urllib.request.Request(
            webhook_url,
            data=json.dumps(data).encode() if data is not None else None,
            headers={"Accept": "application/json", "Content-Type": "application/json"},
            method=method,
        )
        try:
            with urllib.request.urlopen(req, timeout=15, context=self._ctx) as r:
                raw = r.read().decode("utf-8", errors="replace")
                return {"ok": True, "status": r.status, "data": json.loads(raw) if raw else {}}
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace") if e.fp else ""
            return {"ok": False, "status": e.code, "error": body[:500]}
        except Exception as e:
            return {"ok": False, "status": 0, "error": str(e)[:500]}
