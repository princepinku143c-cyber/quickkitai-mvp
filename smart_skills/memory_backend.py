"""Redis + Qdrant memory backends with scoped stores."""
from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Optional

try:
    import redis  # type: ignore
    _redis_cli = redis.Redis(host="localhost", port=6379, db=0, socket_timeout=5)
    _redis_ok = True
except Exception:
    _redis_ok = False

try:
    from qdrant_client import QdrantClient  # type: ignore

    _q_client = QdrantClient(host="localhost", port=6333)
    _q_ok = True
except Exception:
    _q_ok = False


class MemoryBackend:
    def __init__(self) -> None:
        self._local: Dict[str, Dict[str, Any]] = {}
        self._ttls: Dict[str, float] = {}

    def remember(
        self,
        key: str,
        value: Any,
        *,
        scope: str = "global",
        priority: int = 0,
        ttl_seconds: Optional[int] = None,
        user: Optional[str] = None,
        project: Optional[str] = None,
        agent: Optional[str] = None,
        team: Optional[str] = None,
    ) -> None:
        bucket = self._local.setdefault(scope, {})
        item = {
            "value": value,
            "priority": int(priority),
            "ts": time.time(),
        }
        if user:
            item["user"] = user
        if project:
            item["project"] = project
        if agent:
            item["agent"] = agent
        if team:
            item["team"] = team
        bucket[key] = item
        self._ttls[f"{scope}:{key}"] = time.time() + ttl_seconds if ttl_seconds else None
        if _redis_ok:
            try:
                _redis_cli.hset(f"mem:{scope}", key, json.dumps(item))
                if ttl_seconds:
                    _redis_cli.expire(f"mem:{scope}", ttl_seconds)
            except Exception:
                pass
        if _q_ok:
            try:
                payload = dict(item)
                vec = [float(abs(hash(key)) % 1000) / 1000.0]
                _q_client.upsert("smart_skills_memory", [{"id": abs(hash(f"{scope}:{key}")), "vector": vec, "payload": payload}])
            except Exception:
                pass

    def recall(self, key: str, scope: str = "global") -> Optional[Any]:
        self._gc(scope)
        bucket = self._local.get(scope)
        if bucket and key in bucket:
            return bucket[key].get("value")
        if _redis_ok:
            try:
                b = _redis_cli.hget(f"mem:{scope}", key)
                if b:
                    return json.loads(b).get("value")
            except Exception:
                pass
        return None

    def forget(self, key: str, scope: str = "global") -> None:
        bucket = self._local.get(scope)
        if bucket and key in bucket:
            bucket.pop(key, None)
        if _redis_ok:
            try:
                _redis_cli.hdel(f"mem:{scope}", key)
            except Exception:
                pass
        self._ttls.pop(f"{scope}:{key}", None)

    def _gc(self, scope: str) -> None:
        now = time.time()
        dead = [k.split(":", 1)[1] for k, exp in self._ttls.items() if k.startswith(scope + ":") and exp and exp < now]
        for k in dead:
            bucket = self._local.get(scope)
            if bucket and k in bucket:
                bucket.pop(k, None)
                self.forget(k, scope)
