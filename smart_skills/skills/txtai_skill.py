"""Smart Skill: txtai - lightweight all-in-one AI search, embeddings, RAG."""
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


def _tokenize(text: str) -> List[str]:
    return [t.lower() for t in text.replace("\n", " ").split(" ") if t]


def _hash_vector(tokens: Sequence[str], dim: int = 64) -> List[float]:
    v = [0.0] * dim
    for t in set(tokens):
        h = int(hashlib.md5(t.encode("utf-8")).hexdigest()[:8], 16)
        v[h % dim] += (h % 997) / 997.0
    norm = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / norm for x in v]


class TxtaiSkill(SmartSkill):
    metadata = SkillMetadata(
        name="txtai",
        version="1.0.0",
        description="All-in-one AI search/embeddings/rerank/RAG with lightweight pure-Python backend",
        capabilities=["embeddings", "search", "rerank", "rag"],
    )

    def __init__(self) -> None:
        super().__init__()
        self._documents: List[Dict[str, Any]] = []
        self._indexes: Dict[str, Dict[str, Any]] = {}

    def embed_texts(self, texts: List[str]) -> SkillResult:
        def _op() -> Dict[str, Any]:
            vectors = []
            for text in texts:
                vec = _hash_vector(_tokenize(str(text)))
                vectors.append({"text": str(text), "embedding": vec, "dim": len(vec)})
            return {"count": len(vectors), "vectors": [v["embedding"] for v in vectors]}

        return self._execute_with_retry("embed_texts", _op)

    def index(self, index_id: str, docs: List[Dict[str, Any]], embeddings: Optional[List[List[float]]] = None) -> SkillResult:
        def _op() -> Dict[str, Any]:
            store = self._indexes.setdefault(str(index_id), {"docs": [], "vectors": []})
            for idx, doc in enumerate(docs):
                text = str(doc.get("text") or doc.get("content") or "")
                tokens = _tokenize(text)
                vec = _hash_vector(tokens)
                if embeddings and idx < len(embeddings):
                    vec = [float(x) for x in embeddings[idx]]
                store["docs"].append({"id": doc.get("id"), "text": text, "metadata": doc.get("metadata") or {}})
                store["vectors"].append(vec)
            return {"index_id": index_id, "count": len(docs)}

        return self._execute_with_retry("index", _op)

    def search(self, index_id: str, query: str, top_k: int = 5) -> SkillResult:
        def _op() -> List[Dict[str, Any]]:
            store = self._indexes.get(str(index_id))
            if not store or not store["docs"]:
                return {"index_id": index_id, "results": []}
            q_vec = _hash_vector(_tokenize(str(query)))
            scored: List[tuple[float, int]] = []
            for rank, vec in enumerate(store["vectors"]):
                scored.append((_cosine(q_vec, vec), rank))
            scored.sort(reverse=True)
            results = []
            for score, rank in scored[: int(top_k)]:
                doc = store["docs"][rank]
                results.append({"id": doc["id"], "text": doc["text"], "score": round(score, 6), "metadata": doc["metadata"]})
            return {"index_id": index_id, "results": results}

        return self._execute_with_retry("search", _op)

    def rerank(self, index_id: str, query: str, top_k: int = 5) -> SkillResult:
        def _op() -> List[Dict[str, Any]]:
            search_results = self.search(index_id, query, top_k=top_k * 2)
            if isinstance(search_results, SkillResult):
                items = search_results.data or []
            else:
                items = search_results.get("results", [])
            query_tokens = set(_tokenize(query))
            scored = []
            for item in items:
                text = str(item.get("text") or "")
                tokens = set(_tokenize(text))
                overlap = len(query_tokens & tokens)
                score = 0.7 * item.get("score", 0.0) + 0.3 * (overlap / max(len(query_tokens), 1))
                scored.append((score, item))
            scored.sort(reverse=True)
            reranked = [{"id": it.get("id"), "text": it.get("text"), "score": round(s, 6), "metadata": it.get("metadata")} for s, it in scored[: int(top_k)]]
            return {"index_id": index_id, "reranked": reranked}

        return self._execute_with_retry("rerank", _op)

    def rag(self, index_id: str, query: str, top_k: int = 3) -> SkillResult:
        def _op() -> Dict[str, Any]:
            search_results = self.search(index_id, query, top_k=top_k)
            if isinstance(search_results, SkillResult):
                items = search_results.data or []
            else:
                items = search_results.get("results", [])
            contexts = [str(item.get("text") or "") for item in items]
            answer = " ".join(contexts[:2]) if contexts else ""
            return {"query": query, "contexts": contexts, "answer": answer[:800], "sources": len(contexts)}

        return self._execute_with_retry("rag", _op)

    def list_indexes(self) -> List[str]:
        def _op() -> List[str]:
            return list(self._indexes.keys())

        return self._execute_with_retry("list_indexes", _op)
