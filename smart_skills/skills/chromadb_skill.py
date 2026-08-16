"""Smart Skill: chromadb - lightweight vector search with local cosine fallback."""
from __future__ import annotations

import hashlib
import math
from typing import Any, Dict, List, Optional, Sequence

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(x * x for x in b)) or 1.0
    return dot / (na * nb)


def _hash_vector(tokens: Sequence[str], dim: int = 64) -> List[float]:
    v = [0.0] * dim
    for t in set(tokens):
        h = int(hashlib.md5(t.encode("utf-8")).hexdigest()[:8], 16)
        v[h % dim] += (h % 997) / 997.0
    norm = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / norm for x in v]


def _tokenize(text: str) -> List[str]:
    return [t.lower() for t in text.replace("\n", " ").split(" ") if t]


class ChromaDBSkill(SmartSkill):
    metadata = SkillMetadata(
        name="chromadb",
        version="1.0.0",
        description="Lightweight vector search + local cosine fallback",
        capabilities=["vector_search", "embedding_storage"],
    )

    def __init__(self) -> None:
        super().__init__()
        self._collections: Dict[str, Dict[str, Any]] = {}

    def add(self, collection: str, items: List[Dict[str, Any]], embeddings: Optional[List[List[float]]] = None) -> SkillResult:
        def _op() -> Dict[str, Any]:
            col = self._collections.setdefault(collection, {"items": [], "vectors": []})
            count = 0
            for idx, item in enumerate(items):
                text = str(item.get("text") or item.get("content") or "")
                vec = None
                if embeddings and idx < len(embeddings):
                    vec = [float(x) for x in embeddings[idx]]
                if vec is None:
                    vec = _hash_vector(_tokenize(text))
                col["items"].append({"id": item.get("id"), "text": text, "metadata": item.get("metadata") or {}})
                col["vectors"].append(vec)
                count += 1
            return {"collection": collection, "added": count, "total": len(col["items"])}

        return self._execute_with_retry("add", _op)

    def query(self, collection: str, query_embedding: Optional[List[float]] = None, query_text: Optional[str] = None, k: int = 3) -> SkillResult:
        def _op() -> Dict[str, Any]:
            col = self._collections.get(collection)
            if not col or not col["items"]:
                return {"collection": collection, "results": []}
            if query_embedding is None:
                query_embedding = _hash_vector(_tokenize(str(query_text or "")))
            scored: List[tuple[float, int]] = []
            for rank, vec in enumerate(col["vectors"]):
                scored.append((_cosine(query_embedding, vec), rank))
            scored.sort(reverse=True)
            results = []
            for score, rank in scored[: int(k)]:
                item = col["items"][rank]
                results.append({"id": item["id"], "text": item["text"], "score": round(score, 6), "metadata": item["metadata"]})
            return {"collection": collection, "results": results}

        return self._execute_with_retry("query", _op)

    def list_collections(self) -> List[str]:
        def _op() -> List[str]:
            return list(self._collections.keys())

        return self._execute_with_retry("list_collections", _op)
