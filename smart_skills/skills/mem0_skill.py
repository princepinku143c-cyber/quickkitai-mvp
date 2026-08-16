"""Smart Skill: mem0 - long-term memory with scope filtering and compaction."""
from __future__ import annotations

import logging
import time
from collections import defaultdict
from typing import Any, Dict, List, Optional

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult
from smart_skills.memory_backend import MemoryBackend

try:
    import structlog  # type: ignore
    log = structlog.get_logger("mem0_skill")
except Exception:  # pragma: no cover
    log = logging.getLogger("mem0_skill")

PROHIBITED_MEMORY_KEYS = (
    "password", "secret", "api_key", "apikey", "token", "private_key",
    "authorization", "cookie", "session", "ksa",
)


class Mem0Skill(SmartSkill):
    metadata = SkillMetadata(
        name="mem0",
        version="1.0.0",
        description="Long-term memory for agents, with scope filtering and compaction.",
        capabilities=["remember", "recall", "forget", "compact"],
    )

    def __init__(self) -> None:
        super().__init__()
        self.backend = MemoryBackend()
        self._scope_filters: Dict[str, List[str]] = defaultdict(list)
        self._compaction_interval_seconds = 60 * 10
        self._last_compaction = 0.0

    def remember(self, agent_id: str, key: str, value: Any, ttl: Optional[int] = None, scope: Optional[str] = None) -> SkillResult:
        def _run() -> Dict[str, Any]:
            k = str(key)
            if any(tag in k.lower() for tag in PROHIBITED_MEMORY_KEYS):
                raise ValueError("Prohibited memory key pattern")
            mem_scope = scope or agent_id
            self.backend.remember(
                k,
                value,
                scope=mem_scope,
                ttl_seconds=ttl,
                agent=agent_id,
            )
            return {"agent_id": agent_id, "key": k, "scope": mem_scope, "ttl": ttl}

        return self._execute_with_retry("remember", _run)

    def recall(self, agent_id: str, key: str, scope: Optional[str] = None) -> SkillResult:
        def _run() -> Dict[str, Any]:
            mem_scope = scope or agent_id
            value = self.backend.recall(key, scope=mem_scope)
            return {"agent_id": agent_id, "key": key, "scope": mem_scope, "value": value, "found": value is not None}

        return self._execute_with_retry("recall", _run)

    def forget(self, agent_id: str, key: str, scope: Optional[str] = None) -> SkillResult:
        def _run() -> Dict[str, Any]:
            mem_scope = scope or agent_id
            self.backend.forget(key, scope=mem_scope)
            return {"agent_id": agent_id, "key": key, "scope": mem_scope, "deleted": True}

        return self._execute_with_retry("forget", _run)

    def add_scope_filter(self, scope: str, allowed_agent_ids: List[str]) -> SkillResult:
        def _run() -> Dict[str, Any]:
            self._scope_filters[scope] = list(allowed_agent_ids)
            return {"scope": scope, "allowed_agents": allowed_agent_ids}

        return self._execute_with_retry("add_scope_filter", _run)

    def compact(self, agent_id: str, scope: Optional[str] = None, max_per_scope: int = 100) -> SkillResult:
        now = time.time()
        if now - self._last_compaction < self._compaction_interval_seconds:
            return SkillResult(
                skill=self.metadata.name,
                action="compact",
                success=True,
                data={"compacted": 0, "reason": "interval"},
                duration_ms=0.0,
            )

        def _run() -> Dict[str, Any]:
            # Local compaction fallback: remove expired/lowest priority entries.
            mem_scope = scope or agent_id
            compacted = self._compact_local_scope(mem_scope, max_per_scope)
            self._last_compaction = now
            return {"agent_id": agent_id, "scope": mem_scope, "compacted": compacted}

        return self._execute_with_retry("compact", _run)

    def _compact_local_scope(self, scope: str, max_per_scope: int) -> int:
        bucket = self.backend._local.get(scope)
        if not bucket:
            return 0
        keys = list(bucket.keys())
        if len(keys) <= max_per_scope:
            return 0
        to_remove = sorted(keys, key=lambda k: bucket[k].get("ts", 0))[: len(keys) - max_per_scope]
        removed = 0
        for k in to_remove:
            self.backend.forget(k, scope=scope)
            removed += 1
        return removed
