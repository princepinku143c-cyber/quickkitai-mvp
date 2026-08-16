"""Truthful probes for optional GBrain and Honcho memory backends.

The local JSON memory backend remains the durable fallback.  External backends
are selected only after a real health, write, and read probe succeeds; an
environment variable or an installed package is never treated as proof that a
backend is live.

Configuration (URLs only; credentials are read from the process environment):
    QUICKKITAI_GBRAIN_URL   e.g. http://127.0.0.1:8787
    QUICKKITAI_HONCHO_URL    e.g. http://127.0.0.1:8000

Optional endpoint overrides are named ``QUICKKITAI_<BACKEND>_<OP>_PATH`` for
HEALTH, WRITE, READ, and RESTART.  The default paths are deliberately generic
and can be changed for a deployment without changing application code.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from agents.agent_memory import AgentMemory


Transport = Callable[[str, str, dict[str, Any] | None, dict[str, str], float], tuple[int, dict[str, Any]]]


@dataclass(frozen=True)
class BackendConfig:
    name: str
    base_url: str | None
    health_path: str = "/health"
    write_path: str = "/memory"
    read_path: str = "/memory/{key}"
    restart_path: str | None = None

    @classmethod
    def from_env(cls, name: str) -> "BackendConfig":
        prefix = f"QUICKKITAI_{name.upper()}"
        return cls(
            name=name.lower(),
            base_url=os.getenv(f"{prefix}_URL"),
            health_path=os.getenv(f"{prefix}_HEALTH_PATH", "/health"),
            write_path=os.getenv(f"{prefix}_WRITE_PATH", "/memory"),
            read_path=os.getenv(f"{prefix}_READ_PATH", "/memory/{key}"),
            restart_path=os.getenv(f"{prefix}_RESTART_PATH") or None,
        )

    @property
    def configured(self) -> bool:
        return bool(self.base_url and self.base_url.startswith(("http://", "https://")))


def _http_transport(method: str, url: str, payload: dict[str, Any] | None,
                    headers: dict[str, str], timeout: float) -> tuple[int, dict[str, Any]]:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={"Accept": "application/json", **headers},
        method=method,
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8", errors="replace")
            try:
                body = json.loads(raw) if raw else {}
            except json.JSONDecodeError:
                body = {"text": raw[:500]}
            return response.status, body if isinstance(body, dict) else {"data": body}
    except urllib.error.HTTPError as exc:
        return exc.code, {"error": f"http_{exc.code}"}
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return 0, {"error": type(exc).__name__}


def _join(base_url: str, path: str, **values: str) -> str:
    rendered = path.format(**{k: urllib.parse.quote(v, safe="") for k, v in values.items()})
    return base_url.rstrip("/") + "/" + rendered.lstrip("/")


def _headers(name: str) -> dict[str, str]:
    token = os.getenv(f"QUICKKITAI_{name.upper()}_TOKEN")
    return {"Authorization": f"Bearer {token}"} if token else {}


def probe_backend(config: BackendConfig, *, namespace: str = "probe",
                  transport: Transport = _http_transport, timeout: float = 3.0) -> dict[str, Any]:
    """Run health, write, and read against one configured external backend.

    ``live`` is true only when all three operations return successful HTTP
    responses and the read returns the exact probe value.  Errors are reduced
    to type/status metadata so credentials and response bodies are not leaked.
    """
    result: dict[str, Any] = {
        "backend": config.name, "configured": config.configured, "live": False,
        "health": False, "write": False, "read": False, "restart": "not_configured",
        "namespace": namespace,
    }
    if not config.configured:
        result["reason"] = "url_not_configured"
        return result
    headers = {"Content-Type": "application/json", **_headers(config.name)}
    status, body = transport("GET", _join(config.base_url or "", config.health_path), None, headers, timeout)
    result["health"] = 200 <= status < 300
    result["health_status"] = status
    if not result["health"]:
        result["reason"] = body.get("error", "health_failed")
        return result
    key = f"qk_probe_{uuid.uuid4().hex}"
    value = f"verified-{uuid.uuid4().hex}"
    result["_probe_key"] = key
    result["_probe_value"] = value
    payload = {"namespace": namespace, "key": key, "value": value, "probe": True}
    status, body = transport("POST", _join(config.base_url or "", config.write_path), payload, headers, timeout)
    result["write"] = 200 <= status < 300
    result["write_status"] = status
    if not result["write"]:
        result["reason"] = body.get("error", "write_failed")
        return result
    read_url = _join(config.base_url or "", config.read_path, key=key, namespace=namespace)
    if "{namespace}" not in config.read_path and "namespace=" not in read_url:
        read_url += "?namespace=" + urllib.parse.quote(namespace, safe="")
    status, read_body = transport("GET", read_url, None, headers, timeout)
    result["read"] = 200 <= status < 300 and _contains_probe_value(read_body, value)
    result["read_status"] = status
    result["live"] = result["health"] and result["write"] and result["read"]
    if not result["read"]:
        result["reason"] = "read_mismatch" if 200 <= status < 300 else read_body.get("error", "read_failed")
    return result


def probe_restart(config: BackendConfig, *, transport: Transport = _http_transport,
                  timeout: float = 3.0) -> dict[str, Any]:
    """Probe an explicitly configured restart endpoint, never restart implicitly."""
    if not config.configured or not config.restart_path:
        return {"backend": config.name, "restart": "not_configured", "ok": False}
    headers = {"Content-Type": "application/json", **_headers(config.name)}
    status, body = transport("POST", _join(config.base_url or "", config.restart_path), {"probe": True}, headers, timeout)
    return {"backend": config.name, "restart": "verified" if 200 <= status < 300 else "failed",
            "ok": 200 <= status < 300, "status": status,
            "reason": None if 200 <= status < 300 else body.get("error", "restart_failed")}


def _contains_probe_value(body: Any, expected: str) -> bool:
    if isinstance(body, dict):
        return any(_contains_probe_value(value, expected) for value in body.values())
    if isinstance(body, list):
        return any(_contains_probe_value(value, expected) for value in body)
    return body == expected


def probe_isolation(config: BackendConfig, *, transport: Transport = _http_transport,
                    timeout: float = 3.0) -> dict[str, Any]:
    """Verify two namespaces cannot read one another's probe value."""
    if not config.configured:
        return {"backend": config.name, "ok": False, "reason": "url_not_configured"}
    first = probe_backend(config, namespace=f"isolation_a_{uuid.uuid4().hex}", transport=transport, timeout=timeout)
    second = probe_backend(config, namespace=f"isolation_b_{uuid.uuid4().hex}", transport=transport, timeout=timeout)
    cross_read = False
    if first["live"] and second["live"]:
        headers = {"Accept": "application/json", **_headers(config.name)}
        status, body = transport(
            "GET",
            _join(config.base_url or "", config.read_path,
                  key=first["_probe_key"], namespace=second["namespace"]),
            None, headers, timeout,
        )
        cross_read = 200 <= status < 300 and _contains_probe_value(body, first["_probe_value"])
    first.pop("_probe_key", None)
    first.pop("_probe_value", None)
    second.pop("_probe_key", None)
    second.pop("_probe_value", None)
    return {"backend": config.name, "ok": bool(first["live"] and second["live"] and not cross_read),
            "namespace_a": first["namespace"], "namespace_b": second["namespace"],
            "probes": [first, second],
            "cross_read": cross_read,
            "reason": None if first["live"] and second["live"] and not cross_read else "namespace_probe_failed"}


def probe_local_restart_and_isolation(path: Path) -> dict[str, Any]:
    """Exercise the durable fallback across a new instance and two namespaces."""
    namespace_a = f"probe_a_{uuid.uuid4().hex}"
    namespace_b = f"probe_b_{uuid.uuid4().hex}"
    first = AgentMemory(path, namespace=namespace_a)
    first.set("probe", "persisted")
    restarted = AgentMemory(path, namespace=namespace_a)
    isolated = AgentMemory(path, namespace=namespace_b)
    return {"backend": "local", "durable": restarted.get("probe") == "persisted",
            "restart": restarted.get("probe") == "persisted",
            "isolation": isolated.get("probe") is None,
            "namespace": namespace_a}


class VerifiedMemory:
    """Facade that uses an external backend only after a successful probe."""

    def __init__(self, local_path: Path, *, namespace: str = "global",
                 configs: tuple[BackendConfig, ...] | None = None,
                 transport: Transport = _http_transport):
        self.local = AgentMemory(local_path, namespace=namespace)
        self.namespace = namespace
        self.configs = configs or (BackendConfig.from_env("gbrain"), BackendConfig.from_env("honcho"))
        self.transport = transport
        self.external_status = []
        for config in self.configs:
            status = probe_backend(config, namespace=namespace, transport=transport)
            status["restart"] = probe_restart(config, transport=transport)
            status.pop("_probe_key", None)
            status.pop("_probe_value", None)
            self.external_status.append(status)
        self.backend = next((s["backend"] for s in self.external_status if s["live"]), "local")

    def set(self, key: str, value: Any) -> None:
        # Local write is always performed first and remains the fallback of record.
        self.local.set(key, value)
        if self.backend != "local":
            config = next(c for c in self.configs if c.name == self.backend)
            headers = {"Content-Type": "application/json", **_headers(config.name)}
            self.transport("POST", _join(config.base_url or "", config.write_path),
                           {"namespace": self.namespace, "key": key, "value": value}, headers, 3.0)

    def get(self, key: str, default: Any = None) -> Any:
        return self.local.get(key, default)

    def status(self) -> dict[str, Any]:
        return {"selected_backend": self.backend, "external": self.external_status,
                "local_fallback": self.local.health()}
