"""Restart, retention, and namespace isolation tests for local memory backends."""
from __future__ import annotations

import time

from agents.agent_memory import AgentMemory
from agents.advanced_memory import AdvancedMemory


def test_agent_memory_survives_restart_and_is_tenant_safe(tmp_path):
    path = tmp_path / "shared.json"
    first = AgentMemory(path, tenant_id="tenant-a", client_id="client-1")
    first.set_fact("plan", {"tier": "pro"}, category="account", importance=0.9)
    assert first.health()["durable"] is True

    restarted = AgentMemory(path, tenant_id="tenant-a", client_id="client-1")
    assert restarted.get_fact("plan") == {"tier": "pro"}
    assert AgentMemory(path, tenant_id="tenant-b", client_id="client-1").get("plan") is None


def test_agent_memory_retention_and_namespace_delete_are_scoped(tmp_path):
    path = tmp_path / "shared.json"
    a = AgentMemory(path, namespace="a")
    b = AgentMemory(path, namespace="b")
    a.set("expires", "old", ttl=1)
    b.set("kept", "value")
    time.sleep(1.05)
    assert a.purge_expired() == 1
    assert a.delete_namespace() == 0
    assert b.get("kept") == "value"


def test_advanced_memory_namespace_recall_survives_restart(tmp_path):
    first = AdvancedMemory(namespace="tenant-a:client-1", data_dir=tmp_path)
    first.record_event("signup", {"email": "client@example.test"}, importance=0.8)
    first.learn_fact("industry", "real-estate", category="profile")
    assert first.health()["durable"] is True

    restarted = AdvancedMemory(namespace="tenant-a:client-1", data_dir=tmp_path)
    assert restarted.get_knowledge("profile")["industry"] == "real-estate"
    assert restarted.recall("signup", limit=1)[0]["tier"] == "episodic"
    assert AdvancedMemory(namespace="tenant-b:client-1", data_dir=tmp_path).get_knowledge() == {}
