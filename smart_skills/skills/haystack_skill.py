"""Smart Skill: haystack.
Production RAG + hybrid search with BM25-like scoring and normalized term-vector embeddings.
"""
from __future__ import annotations

import hashlib
import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult


def _tokenize(text: str) -> List[str]:
    return [t.lower() for t in text.replace("\n", " ").split(" ") if t]


def _hash_vector(tokens: Sequence[str], dim: int = 64) -> List[float]:
    v = [0.0] * dim
    for t in set(tokens):
        h = int(hashlib.md5(t.encode("utf-8")).hexdigest()[:8], 16)
        idx = h % dim
        val = (h % 997) / 997.0
        v[idx] += val
    norm = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / norm for x in v]


class _Doc:
    __slots__ = ("id", "text", "tokens", "embedding")

    def __init__(self, doc_id: str, text: str) -> None:
        self.id = doc_id
        self.text = text
        self.tokens = _tokenize(text)
        self.embedding = _hash_vector(self.tokens)


class _BM25Index:
    def __init__(self, docs: List[_Doc], k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self._docs = docs
        self._idf: Dict[str, float] = {}
        self._dl: List[int] = [len(d.tokens) for d in docs]
        self._avgdl = sum(self._dl) / len(self._dl) if self._docs else 0.0
        self._postings: Dict[str, List[Tuple[int, int]]] = {}
        # term -> list of (doc_index, term_freq)
        for idx, doc in enumerate(docs):
            tf: Dict[str, int] = {}
            for t in doc.tokens:
                tf[t] = tf.get(t, 0) + 1
            seen: set = set()
            for t, count in tf.items():
                if t not in seen:
                    seen.add(t)
                    self._postings.setdefault(t, []).append((idx, count))
        corpus_size = len(docs)
        for term, plist in self._postings.items():
            self._idf[term] = math.log((corpus_size - len(plist) + 0.5) / (len(plist) + 0.5) + 1.0)

    def score(self, query_tokens: List[str]) -> List[Tuple[float, int]]:
        scores: List[Tuple[float, int]] = []
        dl_map = {idx: dl for idx, dl in enumerate(self._dl)}
        tf_cache: Dict[int, Dict[str, int]] = {}
        for idx, doc in enumerate(self._docs):
            tf_map = tf_cache.setdefault(idx, {})
            for t in doc.tokens:
                tf_map[t] = tf_map.get(t, 0) + 1
        for idx, doc in enumerate(self._docs):
            tf_map = tf_cache[idx]
            score = 0.0
            for t in query_tokens:
                if t not in self._idf:
                    continue
                f = tf_map.get(t, 0)
                if f == 0:
                    continue
                idf = self._idf[t]
                num = f * (self.k1 + 1)
                den = f + self.k1 * (1 - self.b + self.b * dl_map[idx] / (self._avgdl or 1.0))
                score += idf * num / den
            scores.append((score, idx))
        return sorted(scores, reverse=True)


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(x * x for x in b)) or 1.0
    return dot / (na * nb)


class HaystackSkill(SmartSkill):
    metadata = SkillMetadata(
        name="haystack",
        version="1.0.0",
        description="Production RAG, hybrid search",
        capabilities=["bm25", "keyword_search", "embedding"],
    )

    def __init__(self) -> None:
        super().__init__()
        self._docs: Dict[str, _Doc] = {}
        self._index: Optional[_BM25Index] = None

    def add_docs(self, docs: List[Dict[str, str]]) -> List[str]:
        def _add() -> List[str]:
            ids: List[str] = []
            for d in docs:
                doc_id = d.get("id") or hashlib.sha1(d.get("text", "").encode("utf-8")).hexdigest()[:12]
                self._docs[doc_id] = _Doc(doc_id, d.get("text", ""))
                ids.append(doc_id)
            self._index = None
            return ids

        return self._execute_with_retry("add_docs", _add).data  # type: ignore[union-attr]

    def build_index(self, doc_ids: Optional[List[str]] = None) -> Dict[str, Any]:
        def _build() -> Dict[str, Any]:
            if doc_ids:
                docs = [self._docs[d] for d in doc_ids if d in self._docs]
            else:
                docs = list(self._docs.values())
            self._index = _BM25Index(docs)
            return {"indexed": len(docs)}

        return self._execute_with_retry("build_index", _build).data  # type: ignore[union-attr]

    def hybrid_search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        def _search() -> List[Dict[str, Any]]:
            if self._index is None or not self._index._docs:
                self.build_index()
            q_tokens = _tokenize(query)
            q_vec = _hash_vector(q_tokens)
            ranked = []
            seen_docs = {i: d for d in self._docs.values()}
            # rerank by doc id map from current index ints
            id_map = [d.id for d in self._index._docs]  # type: ignore[union-attr]
            for score, idx in self._index.score(q_tokens)[: max(top_k * 4, top_k)]:
                doc = self._index._docs[idx]  # type: ignore[union-attr]
                sim = _cosine(q_vec, doc.embedding)
                hybrid = 0.6 * score + 0.4 * sim
                ranked.append((hybrid, score, sim, doc.id))
            ranked.sort(reverse=True)
            out: List[Dict[str, Any]] = []
            for hybrid, bm25, sim, doc_id in ranked[:top_k]:
                doc = self._docs.get(doc_id)
                out.append({
                    "id": doc_id,
                    "text": doc.text if doc else "",
                    "score": round(hybrid, 6),
                    "bm25_score": round(bm25, 6),
                    "embedding_similarity": round(sim, 6),
                })
            return out

        return self._execute_with_retry("hybrid_search", _search).data  # type: ignore[union-attr]
