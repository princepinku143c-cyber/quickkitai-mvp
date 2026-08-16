#!/usr/bin/env python3
"""Durable, tenant-safe key/value memory used by QuickKitAI agents."""
from __future__ import annotations

import json
import logging
import os
import re
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Optional

try:
    import fcntl
except ImportError:  # pragma: no cover
    fcntl = None

logger = logging.getLogger("agent_memory")
MEMORY_FILE = Path(__file__).resolve().parent.parent / "data" / "shared_memory.json"
LOCK_FILE = MEMORY_FILE.with_suffix(".lock")


class AgentMemory:
    """Process-safe durable memory.

    Legacy callers use the ``global`` namespace. Pass ``namespace`` or
    ``tenant_id``/``client_id`` for isolated client memory.
    """

    def __init__(self, memory_path: Optional[Path] = None, *, namespace: str = "global",
                 tenant_id: Optional[str] = None, client_id: Optional[str] = None):
        self.path = Path(memory_path or MEMORY_FILE)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.namespace = self._validate_namespace(namespace, tenant_id, client_id)
        if not self.path.is_file():
            self._write({})

    @staticmethod
    def _validate_namespace(namespace: str, tenant_id: Optional[str], client_id: Optional[str]) -> str:
        value = f"{tenant_id}:{client_id or '_'}" if tenant_id else (namespace or "global")
        value = str(value).strip()
        if not value or len(value) > 128 or not re.fullmatch(r"[A-Za-z0-9_.:-]+", value):
            raise ValueError("namespace must contain only letters, numbers, _, ., :, or -")
        return value

    @property
    def _lock_path(self) -> Path:
        return LOCK_FILE if self.path == MEMORY_FILE else self.path.with_suffix(".lock")

    @contextmanager
    def _lock(self):
        with open(self._lock_path, "a+", encoding="utf-8") as handle:
            if fcntl:
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                if fcntl:
                    fcntl.flock(handle.fileno(), fcntl.LOCK_UN)

    def _read(self) -> dict:
        try:
            with open(self.path, encoding="utf-8") as handle:
                data = json.load(handle)
            return data if isinstance(data, dict) else {}
        except (json.JSONDecodeError, FileNotFoundError, OSError):
            return {}

    @staticmethod
    def _namespaced(data: dict) -> dict:
        if data.get("_schema") == 2 and isinstance(data.get("namespaces"), dict):
            return data
        # One-time, non-destructive migration of the original flat global map.
        return {"_schema": 2, "namespaces": {"global": data}}

    def _write(self, data: dict) -> None:
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2, ensure_ascii=False, sort_keys=True)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, self.path)

    def _namespace_store(self, data: dict) -> dict:
        return self._namespaced(data)["namespaces"].setdefault(self.namespace, {})

    def get(self, key: str, default: Any = None) -> Any:
        with self._lock():
            value = self._namespace_store(self._read()).get(key, default)
        if isinstance(value, dict) and "_ttl" in value:
            if time.time() > value["_ttl"]:
                self.delete(key)
                return default
            return value.get("_value")
        return value

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        if not isinstance(key, str) or not key.strip():
            raise ValueError("key is required")
        json.dumps(value)  # validate before changing durable state
        if ttl is not None and ttl <= 0:
            raise ValueError("ttl must be positive")
        with self._lock():
            data = self._namespaced(self._read())
            store = data["namespaces"].setdefault(self.namespace, {})
            store[key] = ({"_value": value, "_ttl": time.time() + ttl, "_created": time.time()}
                          if ttl is not None else value)
            self._write(data)

    def set_fact(self, key: str, value: Any, *, ttl: Optional[int] = None,
                 category: str = "general", importance: float = 0.5) -> None:
        if not 0 <= float(importance) <= 1:
            raise ValueError("importance must be between 0 and 1")
        self.set(key, {"value": value, "category": category, "importance": float(importance)}, ttl=ttl)

    def get_fact(self, key: str, default: Any = None) -> Any:
        fact = self.get(key)
        if fact is None:
            return default
        return fact.get("value", default) if isinstance(fact, dict) and "value" in fact else fact

    def delete(self, key: str) -> bool:
        with self._lock():
            data = self._namespaced(self._read())
            store = data["namespaces"].setdefault(self.namespace, {})
            if key not in store:
                return False
            del store[key]
            self._write(data)
            return True

    def keys(self, prefix: str = "") -> list[str]:
        with self._lock():
            keys = list(self._namespace_store(self._read()).keys())
        return [key for key in keys if not prefix or key.startswith(prefix)]

    def get_namespace(self, namespace: str) -> dict:
        prefix = f"{namespace}:"
        with self._lock():
            store = dict(self._namespace_store(self._read()))
        return {key: value for key, value in store.items() if key.startswith(prefix)}

    def increment(self, key: str, amount: int = 1) -> int:
        with self._lock():
            data = self._namespaced(self._read())
            store = data["namespaces"].setdefault(self.namespace, {})
            current = store.get(key, 0)
            if isinstance(current, dict) and "_value" in current:
                current = current["_value"]
            if not isinstance(current, (int, float)):
                raise TypeError("counter value must be numeric")
            new = current + amount
            store[key] = new
            self._write(data)
            return int(new)

    def touch(self, key: str) -> None:
        with self._lock():
            data = self._namespaced(self._read())
            store = data["namespaces"].setdefault(self.namespace, {})
            if key in store:
                if isinstance(store[key], dict):
                    store[key]["_last_accessed"] = time.time()
                else:
                    store[key] = {"_value": store[key], "_last_accessed": time.time(), "_created": time.time()}
                self._write(data)

    def clear(self) -> None:
        """Clear this namespace only."""
        with self._lock():
            data = self._namespaced(self._read())
            data["namespaces"][self.namespace] = {}
            self._write(data)

    def purge_expired(self) -> int:
        with self._lock():
            data = self._namespaced(self._read())
            store = data["namespaces"].setdefault(self.namespace, {})
            expired = [key for key, value in store.items()
                       if isinstance(value, dict) and value.get("_ttl", float("inf")) < time.time()]
            for key in expired:
                del store[key]
            if expired:
                self._write(data)
            return len(expired)

    def delete_namespace(self, namespace: Optional[str] = None) -> int:
        target = self._validate_namespace(namespace or self.namespace, None, None)
        if target != self.namespace:
            raise ValueError("cross-namespace deletion is not permitted")
        with self._lock():
            data = self._namespaced(self._read())
            count = len(data["namespaces"].get(target, {}))
            data["namespaces"].pop(target, None)
            self._write(data)
            return count

    def health(self) -> dict:
        try:
            marker = f"__health__:{time.time_ns()}"
            self.set(marker, {"ok": True}, ttl=60)
            ok = self.get(marker) == {"ok": True}
            self.delete(marker)
            return {"ok": ok, "backend": "json", "durable": ok, "namespace": self.namespace}
        except Exception as exc:
            return {"ok": False, "backend": "json", "durable": False, "namespace": self.namespace, "error": str(exc)}

    def stats(self) -> dict:
        self.purge_expired()
        keys = self.keys()
        return {"total_keys": len(keys), "expired_keys": 0, "active_keys": len(keys),
                "namespace": self.namespace,
                "namespaces": sorted({key.split(":", 1)[0] for key in keys if ":" in key})}
