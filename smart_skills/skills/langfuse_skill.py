"""Smart Skill: langfuse - local LLM tracing + cost tracking with redaction."""
from __future__ import annotations

import logging
import threading
import time
from typing import Any, Dict, List, Optional

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult
from smart_skills.security import redact_secrets

try:
    import structlog  # type: ignore
    log = structlog.get_logger("langfuse_skill")
except Exception:  # pragma: no cover
    log = logging.getLogger("langfuse_skill")


class LangfuseSkill(SmartSkill):
    metadata = SkillMetadata(
        name="langfuse",
        version="1.0.0",
        description="LLM call tracing, monitoring, and cost tracking via local store.",
        capabilities=["trace", "get_trace", "list_traces"],
    )

    def __init__(self) -> None:
        super().__init__()
        self._store: Dict[str, Dict[str, Any]] = {}
        self._index: List[str] = []
        self._max = 5000
        self._lock = threading.Lock()

    def trace(self, name: str, prompt: str, response: str, duration_ms: int = 0, tokens: int = 0) -> SkillResult:
        def _run() -> Dict[str, Any]:
            return self._record_trace({
                "name": name,
                "prompt": prompt,
                "response": response,
                "duration_ms": int(duration_ms),
                "tokens": int(tokens),
            })

        return self._execute_with_retry("trace", _run)

    def get_trace(self, name: str) -> SkillResult:
        def _run() -> Dict[str, Any]:
            # Return the most recent trace for a given name.
            candidates = [t for t in self._index if t == name]
            if not candidates:
                return {"name": name, "found": False, "trace": None}
            return {"name": name, "found": True, "trace": self._store[name]}

        return self._execute_with_retry("get_trace", _run)

    def list_traces(self, limit: int = 50) -> SkillResult:
        def _run() -> Dict[str, Any]:
            items = [self._store[k] for k in self._index[-limit:]]
            return {"traces": items, "count": len(items)}

        return self._execute_with_retry("list_traces", _run)

    def _record_trace(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        now = time.time()
        record = {
            "name": payload.get("name"),
            "prompt": redact_secrets(payload.get("prompt") or ""),
            "response": redact_secrets(payload.get("response") or ""),
            "duration_ms": int(payload.get("duration_ms", 0)),
            "tokens": int(payload.get("tokens", 0)),
            "ts": now,
            "id": f"trace_{int(now * 1000)}",
        }
        key = record["name"]
        with self._lock:
            self._store[key] = record
            self._index.append(key)
            if len(self._index) > self._max:
                oldest = self._index.pop(0)
                self._store.pop(oldest, None)
        return record
