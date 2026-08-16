"""Smart Skill: pgvector - lightweight vector search interface without Postgres."""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(x * x for x in b)) or 1.0
    return dot / (na * nb)


class PGVectorSkill(SmartSkill):
    metadata = SkillMetadata(
        name="pgvector",
        version="1.0.0",
        description="Lightweight vector store interface compatible with pgvector semantics",
        capabilities=["vector_search", "upsert", "similarity"],
    )

    def __init__(self) -> None:
        super().__init__()
        self._connected: bool = False
        self._data: Dict[str, Dict[str, Any]] = {}

    def connect(self, dsn: str) -> SkillResult:
        def _op() -> Dict[str, Any]:
            self._connected = True
            return {"connected": True, "dsn": str(dsn)}

        return self._execute_with_retry("connect", _op)

    def upsert(self, table: str, rows: List[Dict[str, Any]]) -> SkillResult:
        def _op() -> Dict[str, Any]:
            if not self._connected:
                return {"ok": False, "error": "call connect() first"}
            store = self._data.setdefault(str(table), {})
            count = 0
            for row in rows:
                key = row.get("id")
                if key is None:
                    continue
                store[str(key)] = {
                    "embedding": [float(x) for x in row.get("vector", [])],
                    "metadata": row.get("metadata", {}),
                }
                count += 1
            return {"table": table, "upserted": count, "table_total": len(store)}

        return self._execute_with_retry("upsert", _op)

    def search(self, table: str, query_vector: Sequence[float], top_k: int = 3) -> SkillResult:
        def _op() -> Dict[str, Any]:
            if not self._connected:
                return {"ok": False, "error": "call connect() first"}
            store = self._data.get(str(table))
            if not store:
                return {"table": table, "results": []}
            scored = []
            for key, row in store.items():
                score = _cosine(list(query_vector), row["embedding"])
                scored.append((score, key, row["metadata"]))
            scored.sort(reverse=True)
            results = [{"id": key, "score": round(s, 6), "metadata": meta} for s, key, meta in scored[: int(top_k)]]
            return {"table": table, "results": results}

        return self._execute_with_retry("search", _op)
