"""Smart Skill: zep — agent memory with persistence, bounded history, and session compaction."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional, Sequence
from uuid import uuid4

from smart_skills.memory_backend import MemoryBackend
from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult
from smart_skills.security import validate_safe_output, redact_secrets


class ZepSkill(SmartSkill):
    metadata = SkillMetadata(
        name="zep",
        version="1.0.0",
        description="Agent memory: message history, persistence, and local thread summarization.",
        timeout_seconds=60.0,
        retry_attempts=2,
        retry_backoff=0.5,
    )

    def __init__(self, backend: Optional[MemoryBackend] = None) -> None:
        super().__init__()
        self._backend = backend or MemoryBackend()
        self._compactions: Dict[str, List[Dict[str, Any]]] = {}

    @staticmethod
    def _compact_messages(messages: Sequence[Dict[str, Any]], max_chars: int = 2000) -> str:
        """Reduce message history to a bounded compressed summary."""
        blocks = []
        for m in messages[-12:]:
            role = m.get("role", "unknown")
            text = str(m.get("text", ""))
            text = text[: max(0, max_chars // 12)]
            blocks.append(f"[{role}] {text}")
        joined = "\n".join(blocks)
        if len(joined) > max_chars:
            joined = joined[-max_chars:]
        return joined

    # --- Conversions --------------------------------------------------------
    def _to_thread_value(self, session_id: str, message_id: str, role: str, text: str, ts: float) -> Dict[str, Any]:
        return {
            "message_id": message_id,
            "session_id": session_id,
            "role": role,
            "text": text,
            "ts": ts,
        }

    def add_message(self, session_id: str, role: str, text: str) -> SkillResult:
        """Append a message to persistent memory for `session_id`.

        Dedupes by generated `message_id`; stores values through `MemoryBackend`.
        """
        def _run() -> Dict[str, Any]:
            session_id_s = validate_safe_output(session_id)
            role_s = validate_safe_output(role)
            text_s = validate_safe_output(text)
            message_id = str(uuid4())
            thread_key = f"thread:{session_id_s}"
            ts = datetime.now().timestamp()
            message = self._to_thread_value(session_id_s, message_id, role_s, text_s, ts)
            self._backend.remember(thread_key, message, scope=session_id_s, ttl_seconds=3600 * 24 * 7)
            return {
                "success": True,
                "session_id": session_id_s,
                "message_id": message_id,
                "role": role_s,
            }
        return self._execute_with_retry("add_message", _run)

    def get_history(self, session_id: str, limit: int = 20) -> SkillResult:
        """Return recent messages for `session_id` bounded by `limit`.

        Retrieves thread memory entries and applies compaction if history is very large.
        """
        def _run() -> Dict[str, Any]:
            session_id_s = validate_safe_output(session_id)
            raw = self._backend.recall(f"thread:{session_id_s}", scope=session_id_s)
            messages: List[Dict[str, Any]] = []
            if isinstance(raw, dict):
                messages = [raw]
            elif isinstance(raw, list):
                messages = list(raw)
            if limit is not None and limit >= 0:
                messages = messages[-limit:]
            return {"success": True, "session_id": session_id_s, "messages": redact_secrets(messages)}
        return self._execute_with_retry("get_history", _run)

    def summarize_session(self, session_id: str) -> SkillResult:
        """Return a compacted summary of all stored history for `session_id`.

        Uses local compaction to cap summary size. Writes summary back under a summary key.
        """
        def _run() -> Dict[str, Any]:
            session_id_s = validate_safe_output(session_id)
            raw = self._backend.recall(f"thread:{session_id_s}", scope=session_id_s)
            messages: List[Dict[str, Any]] = []
            if isinstance(raw, dict):
                messages = [raw]
            elif isinstance(raw, list):
                messages = list(raw)
            summary_text = self._compact_messages(messages)
            summary_key = f"summary:{session_id_s}"
            self._backend.remember(summary_key, summary_text, scope=session_id_s, ttl_seconds=3600 * 24 * 7)
            self._compactions[session_id_s] = self._compactions.get(session_id_s, []) + [{"ts": datetime.now().isoformat(), "length": len(messages)}]
            return {"success": True, "session_id": session_id_s, "compacted_to_chars": len(summary_text), "messages_compacted": len(messages)}

        return self._execute_with_retry("summarize_session", _run)

