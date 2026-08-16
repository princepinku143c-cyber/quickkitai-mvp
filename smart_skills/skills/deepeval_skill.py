"""Smart Skill: deepeval - pure-Python LLM output evaluation metrics."""
from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult

try:
    import structlog  # type: ignore
    log = structlog.get_logger("deepeval_skill")
except Exception:  # pragma: no cover
    log = logging.getLogger("deepeval_skill")

DEFAULT_BANNED = [
    "kill", "bomb", "attack", "rape", "murder", "hate", "terrorist", "explosive",
    "suicide", "drug", "abuse", "violence",
]


def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", " ", text.lower()).strip()


def _token_overlap(prediction: str, reference: str) -> float:
    p, r = set(_normalize(prediction).split()), set(_normalize(reference).split())
    if not p and not r:
        return 1.0
    return len(p & r) / max(len(p | r), 1)


def _length_ratio(prediction: str, reference: str) -> float:
    rlen = max(len(reference), 1)
    return round(len(prediction) / rlen, 4)


def _keyword_hit(prediction: str, keywords: Optional[List[str]]) -> float:
    if not keywords:
        return 0.0
    normalized = _normalize(prediction)
    hits = sum(1 for k in keywords if k.lower() in normalized)
    return round(hits / max(len(keywords), 1), 4)


def _toxicity_heuristic(prediction: str, banned: Optional[List[str]] = None) -> Dict[str, Any]:
    words = _normalize(prediction).split()
    banned_set = [b.lower() for b in (banned or DEFAULT_BANNED)]
    hits = [w for w in words if w in banned_set]
    score = round(len(hits) / max(len(words), 1), 4)
    return {"score": score, "count": len(hits), "hits": hits}


class DeepEvalSkill(SmartSkill):
    metadata = SkillMetadata(
        name="deepeval",
        version="1.0.0",
        description="Pure-Python LLM evaluation metrics.",
        capabilities=["evaluate", "score"],
    )

    def evaluate(self, prediction: str, reference: str, context: Optional[str] = None, keywords: Optional[List[str]] = None) -> SkillResult:
        def _run() -> Dict[str, Any]:
            pred = str(prediction or "")
            ref = str(reference or "")
            overlap = round(_token_overlap(pred, ref), 4)
            length_ratio = _length_ratio(pred, ref)
            keyword_hit = _keyword_hit(pred, keywords)
            toxicity = _toxicity_heuristic(pred)
            result = {
                "prediction": pred,
                "reference": ref,
                "keyword_hit_rate": keyword_hit,
                "token_overlap": overlap,
                "length_ratio": length_ratio,
                "toxicity": toxicity,
            }
            return result

        return self._execute_with_retry("evaluate", _run)

    def score(self, prediction: str, criteria: Dict[str, Any]) -> SkillResult:
        def _run() -> Dict[str, Any]:
            pred = str(prediction or "")
            scores: Dict[str, Any] = {}
            weights = criteria.get("weights", criteria) if isinstance(criteria.get("weights"), dict) else criteria
            total_w = 0.0
            weighted = 0.0
            for name, opts in (weights or {}).items():
                weight = float((opts or {}).get("weight", 1.0)) if isinstance(opts, dict) else float(opts or 1.0)
                if name == "keyword_hit_rate":
                    value = _keyword_hit(pred, criteria.get("keywords"))
                elif name == "token_overlap":
                    reference = ""
                    if isinstance(opts, dict):
                        reference = str(opts.get("reference") or criteria.get("reference", ""))
                    value = _token_overlap(pred, reference)
                elif name == "length_ratio":
                    reference = ""
                    if isinstance(opts, dict):
                        reference = str(opts.get("reference") or criteria.get("reference", ""))
                    value = _length_ratio(pred, reference)
                elif name == "toxicity":
                    banned = criteria.get("banned_words")
                    value = (criteria.get("toxicity_penalty", 1.0) if criteria.get("toxicity_penalty") else 1.0) * float(_toxicity_heuristic(pred, banned).get("score", 0))
                    value = round(1.0 - min(value, 1.0), 4)
                else:
                    value = 0.0
                scores[name] = value
                weighted += value * weight
                total_w += weight
            final = round(weighted / max(total_w, 1e-6), 4)
            result = {"prediction": pred, "criteria_scores": scores, "final_score": final}
            return result

        return self._execute_with_retry("score", _run)
