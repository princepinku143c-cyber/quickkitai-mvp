"""Smart Skill: llamaindex.
Document indexing + advanced RAG with chunking, inverted index, and local similarity scoring.
"""
from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Optional, Sequence

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult


def _tokenize(text: str) -> List[str]:
    return [t.lower() for t in re.findall(r"[A-Za-z0-9_]+", text) if t]


def _chunk(text: str, size: int = 120, overlap: int = 30) -> List[str]:
    words = text.split()
    chunks: List[str] = []
    i = 0
    while i < len(words):
        chunks.append(" ".join(words[i : i + size]))
        i += size - overlap
    return chunks


def _hash_vector(tokens: Sequence[str], dim: int = 64) -> List[float]:
    v = [0.0] * dim
    for t in set(tokens):
        h = int(hashlib.md5(t.encode("utf-8")).hexdigest()[:8], 16)
        v[h % dim] += (h % 997) / 997.0
    norm = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / norm for x in v]


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(x * x for x in b)) or 1.0
    return dot / (na * nb)


class _Chunk:
    __slots__ = ("doc_id", "chunk_id", "text", "metadata", "tokens", "embedding")

    def __init__(self, doc_id: str, chunk_id: int, text: str, metadata: Dict[str, Any]) -> None:
        self.doc_id = doc_id
        self.chunk_id = chunk_id
        self.text = text
        self.metadata = metadata
        self.tokens = _tokenize(text)
        self.embedding = _hash_vector(self.tokens)


class LlamaIndexSkill(SmartSkill):
    metadata = SkillMetadata(
        name="llamaindex",
        version="1.0.0",
        description="Document indexing, advanced RAG",
        capabilities=["indexing", "chunking", "query"],
    )

    def __init__(self) -> None:
        super().__init__()
        self._documents: Dict[str, Dict[str, Any]] = {}
        self._chunks: List[_Chunk] = []
        self._inverted: Dict[str, List[int]] = {}
        for idx, c in enumerate(self._chunks):
            for t in c.tokens:
                self._inverted.setdefault(t, []).append(idx)

    def index_document(self, doc_id: str, text: str, meta: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        def _index() -> Dict[str, Any]:
            chunks = _chunk(text)
            metadata = meta or {}
            self._documents[doc_id] = {"text": text, "metadata": metadata, "chunk_count": len(chunks)}
            start = len(self._chunks)
            for i, chunk_text in enumerate(chunks):
                c = _Chunk(doc_id, i, chunk_text, metadata)
                self._chunks.append(c)
                idx = start + i
                for t in c.tokens:
                    self._inverted.setdefault(t, []).append(idx)
            return {"doc_id": doc_id, "chunks_created": len(chunks)}

        return self._execute_with_retry("index_document", _index).data  # type: ignore[union-attr]

    def query(self, query_text: str, top_k: int = 3) -> List[Dict[str, Any]]:
        def _query() -> List[Dict[str, Any]]:
            q_tokens = _tokenize(query_text)
            q_vec = _hash_vector(q_tokens)
            # candidate chunk indices from inverted index
            candidates: List[int] = []
            seen: set = set()
            for t in q_tokens:
                for idx in self._inverted.get(t, []):
                    if idx not in seen:
                        seen.add(idx)
                        candidates.append(idx)
            if not candidates:
                candidates = set(range(len(self._chunks)))
            scored: List[Tuple[float, int]] = []
            for idx in candidates:
                chunk = self._chunks[idx]
                sim = _cosine(q_vec, chunk.embedding)
                tf_overlap = sum(1 for t in q_tokens if t in chunk.tokens)
                score = 0.8 * sim + 0.2 * (tf_overlap / (len(q_tokens) or 1))
                scored.append((score, idx))
            scored.sort(reverse=True)
            out: List[Dict[str, Any]] = []
            for score, idx in scored[:top_k]:
                chunk = self._chunks[idx]
                out.append({
                    "doc_id": chunk.doc_id,
                    "chunk_id": chunk.chunk_id,
                    "text": chunk.text,
                    "score": round(score, 6),
                    "metadata": chunk.metadata,
                })
            return out

        return self._execute_with_retry("query", _query).data  # type: ignore[union-attr]

    def list_documents(self) -> List[Dict[str, Any]]:
        def _list() -> List[Dict[str, Any]]:
            return [
                {"doc_id": doc_id, "chunk_count": info["chunk_count"], "metadata": info["metadata"]}
                for doc_id, info in sorted(self._documents.items())
            ]

        return self._execute_with_retry("list_documents", _list).data  # type: ignore[union-attr]
