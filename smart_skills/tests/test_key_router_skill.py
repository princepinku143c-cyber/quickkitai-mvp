"""Tests for Key Router Skill."""
import pytest
from smart_skills.skills.key_router_skill import KeyRouterSkill, _check_key_health, _load_pool, _save_pool


def test_key_router_instantiation():
    s = KeyRouterSkill(pool_path="/tmp/test_key_pool.json")
    assert s.metadata.name == "key_router"


def test_configure_and_status():
    s = KeyRouterSkill(pool_path="/tmp/test_key_pool.json")
    r = s.configure(["key123", "key456"])
    assert r.success is True
    d = r.data
    if isinstance(d, dict):
        assert d["pool_size"] == 2

    r2 = s.pool_status()
    assert r2.success is True
    d2 = r2.data
    if isinstance(d2, dict):
        keys = d2.get("keys", [])
        assert len(keys) == 2


def test_rotate():
    s = KeyRouterSkill(pool_path="/tmp/test_key_pool.json")
    s.configure(["key_a", "key_b"])
    # Mark key 0 as unhealthy
    s._pool["keys"][0]["healthy"] = False
    r = s.rotate()
    assert r.success is True
    d = r.data
    if isinstance(d, dict):
        assert d["new_index"] == 1


def test_apply_active_key():
    s = KeyRouterSkill(pool_path="/tmp/test_key_pool.json")
    s.configure(["test_active_key_value"])
    r = s.apply_active_key()
    assert r.success is True


def test_history():
    s = KeyRouterSkill(pool_path="/tmp/test_key_pool.json")
    s.configure(["k1", "k2"])
    # Add some history entries by calling health_check
    s._pool["history"].append({"ts": "t1", "key_index": 0, "healthy": True, "error": None})
    s._pool["history"].append({"ts": "t2", "key_index": 1, "healthy": False, "error": "429"})
    h = s.history(limit=2)
    assert h.success is True


def test_load_pool_empty():
    p = _load_pool("/tmp/nonexistent_key_pool.json")
    assert "keys" in p
    assert p["keys"] == []
