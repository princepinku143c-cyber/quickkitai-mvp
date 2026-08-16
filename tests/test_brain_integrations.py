"""Truthful GBrain/Honcho probe tests with no external service dependency."""
from __future__ import annotations

from urllib.parse import parse_qs, urlparse

from agents.brain_integrations import (
    BackendConfig,
    VerifiedMemory,
    probe_backend,
    probe_isolation,
    probe_local_restart_and_isolation,
    probe_restart,
)


def fake_transport_factory():
    store: dict[tuple[str, str], str] = {}
    calls: list[tuple[str, str]] = []

    def transport(method, url, payload, headers, timeout):
        parsed = urlparse(url)
        calls.append((method, parsed.path))
        if parsed.path == "/health":
            return 200, {"status": "ok"}
        if parsed.path == "/restart":
            return 200, {"restarted": True}
        if method == "POST" and parsed.path == "/memory":
            store[(payload["namespace"], payload["key"])] = payload["value"]
            return 201, {"stored": True}
        if method == "GET" and parsed.path.startswith("/memory/"):
            key = parsed.path.rsplit("/", 1)[-1]
            namespace = parse_qs(parsed.query).get("namespace", [""])[0]
            if (namespace, key) not in store:
                return 404, {"error": "not_found"}
            return 200, {"value": store[(namespace, key)]}
        return 404, {"error": "not_found"}

    return transport, store, calls


def test_unconfigured_backend_is_not_claimed_live():
    result = probe_backend(BackendConfig(name="gbrain", base_url=None))
    assert result["live"] is False
    assert result["reason"] == "url_not_configured"


def test_external_backend_requires_health_write_and_exact_read():
    transport, store, _ = fake_transport_factory()
    config = BackendConfig(name="gbrain", base_url="http://gbrain", restart_path="/restart")
    result = probe_backend(config, namespace="tenant-a:client-1", transport=transport)
    assert result["live"] is True
    assert result["health"] is True and result["write"] is True and result["read"] is True
    assert result["_probe_key"]
    assert store
    restart = probe_restart(config, transport=transport)
    assert restart == {"backend": "gbrain", "restart": "verified", "ok": True, "status": 200, "reason": None}


def test_external_namespace_isolation_probe_is_truthful():
    transport, _, _ = fake_transport_factory()
    config = BackendConfig(name="honcho", base_url="http://honcho")
    result = probe_isolation(config, transport=transport)
    assert result["ok"] is True
    assert result["cross_read"] is False


def test_local_fallback_survives_restart_and_isolation(tmp_path):
    result = probe_local_restart_and_isolation(tmp_path / "memory.json")
    assert result == {
        "backend": "local",
        "durable": True,
        "restart": True,
        "isolation": True,
        "namespace": result["namespace"],
    }


def test_verified_memory_keeps_local_fallback_and_redacts_probe_values(tmp_path):
    transport, _, calls = fake_transport_factory()
    config = BackendConfig(name="gbrain", base_url="http://gbrain")
    memory = VerifiedMemory(tmp_path / "memory.json", namespace="tenant-a:client-1",
                            configs=(config,), transport=transport)
    assert memory.backend == "gbrain"
    memory.set("plan", "pro")
    assert memory.get("plan") == "pro"
    assert any(path == "/memory" for method, path in calls if method == "POST")
    status = memory.status()
    assert "_probe_key" not in str(status)
    assert "_probe_value" not in str(status)
    assert status["local_fallback"]["durable"] is True
