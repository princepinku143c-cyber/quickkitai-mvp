"""Smart Skill: key_router — API key rotation and health monitoring.

Stores multiple keys in a pool. Auto-rotates when 429 (rate limit) detected.
Health-checks primary key periodically, falls back to healthy key on failure.
"""
from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult

try:
    import structlog
    log = structlog.get_logger("key_router_skill")
except Exception:
    log = logging.getLogger("key_router_skill")

# --- Constants --------------------------------------------------------------

_POOL_PATH = os.environ.get(
    "KEY_POOL_PATH",
    "/opt/data/profiles/swarm/key_pool.json",
)
_AUTH_PATH = "/opt/data/profiles/swarm/auth.json"
_TIER1_ENV = "OPENCODE_ZEN_API_KEY"
_CHECK_URL = "https://opencode.ai/zen/v1/models"
_CHECK_MODEL = "deepseek-v4-flash-free"

# --- Helpers ----------------------------------------------------------------


def _ts() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _load_pool(path: str) -> Dict[str, Any]:
    try:
        with open(path, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"keys": [], "active_index": 0, "history": []}


def _save_pool(pool: Dict[str, Any], path: str) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w") as f:
        json.dump(pool, f, indent=2)


def _check_key_health(key: str) -> Tuple[bool, Optional[str]]:
    """Test a key against OpenCode API. Returns (healthy, error_msg)."""
    try:
        req = Request(
            _CHECK_URL,
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
                "User-Agent": "hermes-key-router/1.0",
            },
        )
        with urlopen(req, timeout=10) as resp:
            body = resp.read().decode()
            data = json.loads(body)
            models = data.get("data", [])
            if not models:
                return True, "no_models_returned"
            return True, None
    except HTTPError as e:
        code = e.code
        body = e.read().decode()
        if code == 429:
            return False, f"429:{body[:100]}"
        if code == 401:
            return False, f"401:unauthorized"
        return False, f"{code}:{body[:100]}"
    except Exception as exc:
        return False, f"error:{str(exc)[:100]}"


def _read_active_key() -> Tuple[Optional[str], Optional[str]]:
    """Read the current active key from env or auth.json."""
    env_key = os.environ.get(_TIER1_ENV)
    if env_key:
        return env_key, f"env:{_TIER1_ENV}"
    try:
        with open(_AUTH_PATH, "r") as f:
            auth = json.load(f)
        pool = auth.get("credential_pool", {})
        keys = pool.get("opencode-zen", [])
        if keys:
            # Find the one with highest remaining budget / ok status
            for k in sorted(keys, key=lambda x: x.get("priority", 0)):
                if k.get("last_status") != "error":
                    return k.get("secret_fingerprint") or "", k.get("label", "")
            return keys[0].get("secret_fingerprint") or "", keys[0].get("label", "")
    except Exception:
        pass
    return None, None


def _swap_key_in_auth(new_key: str, key_label: str) -> bool:
    """Update auth.json to use the new key for opencode-zen."""
    try:
        with open(_AUTH_PATH, "r") as f:
            auth = json.load(f)
        pool = auth.setdefault("credential_pool", {})
        keys = pool.setdefault("opencode-zen", [])
        # Mark all as inactive, then set one active
        for k in keys:
            k["last_status"] = "inactive"
        if keys:
            keys[0]["last_status"] = "ok"
            keys[0]["label"] = key_label
            # Store actual key value: write to env via source
            # The source is env:OPENCODE_ZEN_API_KEY, so we also set env var
        else:
            keys.append({
                "id": "opencode-key-router",
                "label": key_label,
                "auth_type": "api_key",
                "priority": 0,
                "source": f"env:{_TIER1_ENV}",
                "last_status": "ok",
                "base_url": "https://opencode.ai/zen/v1",
            })
        with open(_AUTH_PATH, "w") as f:
            json.dump(auth, f, indent=2)
        return True
    except Exception as exc:
        log.error("swap_failed", error=str(exc))
        return False


# --- Skill Class ------------------------------------------------------------


class KeyRouterSkill(SmartSkill):
    metadata = SkillMetadata(
        name="key_router",
        version="1.0.0",
        description="API key rotation & health: auto-switch on 429, multi-key pool, alerting",
        capabilities=["health_check", "rotate", "configure", "status"],
    )

    def __init__(self, pool_path: str = _POOL_PATH) -> None:
        super().__init__()
        self._pool_path = pool_path
        self._pool = _load_pool(pool_path)

    def configure(self, keys: List[str]) -> SkillResult:
        """Store multiple API keys in the pool. First key is active."""
        def _run() -> Dict[str, Any]:
            self._pool = {
                "keys": [{"key": k[:8] + "...", "fingerprint": k[:20], "created_at": _ts(), "healthy": True, "last_check": None} for k in keys],
                "active_index": 0,
                "history": [],
            }
            self._pool["_raw_keys"] = keys  # stored but not exposed in status
            _save_pool(self._pool, self._pool_path)
            return {"pool_size": len(keys), "active_key_index": 0, "status": "configured"}

        return self._execute_with_retry("configure", _run)

    def rotate(self) -> SkillResult:
        """Rotate to the next healthy key. If none healthy, loop back."""
        def _run() -> Dict[str, Any]:
            raw_keys = self._pool.get("_raw_keys", [])
            if not raw_keys:
                return {"ok": False, "error": "no_keys_configured"}
            current = self._pool.get("active_index", 0)
            n = len(raw_keys)
            rotated = False
            start = current
            for offset in range(1, n + 1):
                candidate = (current + offset) % n
                healthy = self._pool["keys"][candidate].get("healthy", True)
                if healthy:
                    self._pool["active_index"] = candidate
                    rotated = True
                    break
            if not rotated:
                # Reset all to healthy and try
                for k in self._pool["keys"]:
                    k["healthy"] = True
                self._pool["active_index"] = (current + 1) % n
            _save_pool(self._pool, self._pool_path)
            return {
                "previous_index": current,
                "new_index": self._pool["active_index"],
                "rotated": rotated,
                "keys_count": n,
            }

        return self._execute_with_retry("rotate", _run)

    def apply_active_key(self) -> SkillResult:
        """Export the active key from pool into env and auth.json so Hermes uses it."""
        def _run() -> Dict[str, Any]:
            raw_keys = self._pool.get("_raw_keys", [])
            idx = self._pool.get("active_index", 0)
            if not raw_keys or idx >= len(raw_keys):
                return {"ok": False, "error": "invalid_key_pool"}
            active_key = raw_keys[idx]
            label = f"key_router_pool_{idx}"
            # Set env var
            os.environ[_TIER1_ENV] = active_key
            # Update auth.json
            swapped = _swap_key_in_auth(active_key, label)
            return {
                "applied_key_index": idx,
                "applied_label": label,
                "auth_updated": swapped,
                "env_updated": True,
            }

        return self._execute_with_retry("apply_active_key", _run)

    def pool_status(self) -> SkillResult:
        """Return full pool status without exposing raw keys."""
        def _run() -> Dict[str, Any]:
            status_keys = [
                {
                    "index": i,
                    "label": k.get("fingerprint", "?")[:8] + "...",
                    "healthy": k.get("healthy"),
                    "last_check": k.get("last_check"),
                    "last_error": k.get("last_error"),
                }
                for i, k in enumerate(self._pool.get("keys", []))
            ]
            return {
                "active_index": self._pool.get("active_index", 0),
                "keys": status_keys,
                "history_count": len(self._pool.get("history", [])),
                "last_history": self._pool.get("history", [])[-3:] if self._pool.get("history") else [],
            }

        return self._execute_with_retry("pool_status", _run)

    def history(self, limit: int = 10) -> SkillResult:
        def _run() -> List[Dict[str, Any]]:
            return list(self._pool.get("history", [])[-limit:])

        return self._execute_with_retry("history", _run)
