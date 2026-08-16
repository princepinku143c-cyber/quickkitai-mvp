"""Smart Skill: ragas — RAG quality evaluation heuristics."""
from __future__ import annotations

import re
from difflib import SequenceMatcher
from typing import Any, Dict, List, Optional, Sequence

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult
from smart_skills.security import validate_safe_output, redact_secrets, remove_pii


class RAGASSkill(SmartSkill):
    metadata = SkillMetadata(
        name="ragas",
        version="1.0.0",
        description="RAG quality metrics: faithfulness, context precision, answer relevance.",
        timeout_seconds=60.0,
        retry_attempts=2,
        retry_backoff=0.5,
    )

    def _tokenize(self, text: str) -> List[str]:
        return re.findall(r"[a-zA-Z0-9']+", (text or "").lower())

    def _overlap(self, tokens_a: Sequence[str], tokens_b: Sequence[str]) -> float:
        set_a = set(tokens_a)
        set_b = set(tokens_b)
        if not set_a or not set_b:
            return 0.0
        return len(set_a & set_b) / len(set_a | set_b)

    def faithfulness(self, answer: str, contexts: Sequence[str]) -> SkillResult:
        """Estimate faithfulness via claim overlap against retrieved contexts.

        Score reflects what fraction of answer tokens also appear across contexts.
        Returns 0.0 for empty answer / empty contexts.
        """
        def _run() -> Dict[str, Any]:
            safe_answer = validate_safe_output(answer)
            safe_contexts = [validate_safe_output(c) for c in contexts]
            if not safe_contexts or not safe_answer.strip():
                return {"score": 0.0, "method": "claim_overlap", "contexts_checked": len(safe_contexts)}
            answer_tokens = self._tokenize(safe_answer)
            encountered = set()
            for ctx in safe_contexts:
                encountered.update(self._tokenize(ctx))
            overlap = len(set(answer_tokens) & encountered)
            score = overlap / max(1, len(answer_tokens))
            return {
                "score": round(min(max(score, 0.0), 1.0), 4),
                "overlap_tokens": overlap,
                "answer_tokens": len(answer_tokens),
                "method": "claim_overlap",
            }
        return self._execute_with_retry("faithfulness", _run)

    def context_precision(self, query: str, contexts: Sequence[str], relevant_ids: Sequence[int]) -> SkillResult:
        """Compute context precision as fraction of ranked contexts marked relevant at each cutoff.

        `relevant_ids` should contain the index positions of contexts that are actually relevant.
        """
        def _run() -> Dict[str, Any]:
            safe_query = validate_safe_output(query)
            safe_contexts = [validate_safe_output(c) for c in contexts]
            rel_set = set(int(i) for i in relevant_ids if 0 <= i < len(safe_contexts))
            if not safe_contexts:
                return {"score": 0.0, "relevant_contexts": 0, "total_contexts": 0}
            relevant_hits = sum(1 for idx in range(len(safe_contexts)) if idx in rel_set)
            score = relevant_hits / max(1, len(safe_contexts))
            return {
                "score": round(min(max(score, 0.0), 1.0), 4),
                "relevant_contexts": relevant_hits,
                "total_contexts": len(safe_contexts),
                "query": safe_query[:200],
            }
        return self._execute_with_retry("context_precision", _run)

    def answer_relevance(self, query: str, answer: str) -> SkillResult:
        """Estimate answer relevance against query via lexical similarity (SequenceMatcher)."""
        def _run() -> Dict[str, Any]:
            safe_query = validate_safe_output(query)
            safe_answer = validate_safe_output(answer)
            q = (safe_query or "").strip()
            a = (safe_answer or "").strip()
            if not q or not a:
                return {"score": 0.0, "method": "lexical_similarity"}
            ratio = SequenceMatcher(None, q.lower(), a.lower()).ratio()
            return {
                "score": round(min(max(ratio, 0.0), 1.0), 4),
                "method": "lexical_similarity",
            }
        return self._execute_with_retry("answer_relevance", _run)
