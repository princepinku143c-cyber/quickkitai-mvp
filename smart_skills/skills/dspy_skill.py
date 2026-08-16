"""Smart Skill: dspy - data-driven prompt optimization."""
from __future__ import annotations

import hashlib
import json
import math
import random
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult


SCORE_KEYS = (
    "specificity",
    "coverage",
    "clarity",
    "length",
    "injection_guard",
    "pii_clean",
)


def _default_score_weights() -> Dict[str, float]:
    return {
        "specificity": 0.25,
        "coverage": 0.3,
        "clarity": 0.2,
        "length": 0.1,
        "injection_guard": 0.1,
        "pii_clean": 0.05,
    }


def _split_into_sentences(text: str) -> List[str]:
    # Simple sentence splitter for heuristic scoring.
    parts = []
    current = ""
    for ch in text:
        current += ch
        if ch in ".!?\n":
            s = current.strip()
            if s:
                parts.append(s)
            current = ""
    if current.strip():
        parts.append(current.strip())
    return parts


def _compute_scores(prompt: str, examples: Sequence[Dict[str, Any]]) -> Dict[str, float]:
    scores: Dict[str, float] = {}
    scores["length"] = min(1.0, max(0.0, 1.0 - abs(len(prompt.split()) - 60) / 120.0))
    sentences = _split_into_sentences(prompt)
    if sentences:
        avg_tokens = sum(len(s.split()) for s in sentences) / len(sentences)
        scores["specificity"] = max(0.0, min(1.0, avg_tokens / 18.0))
    else:
        scores["specificity"] = 0.0

    explicit = sum(1 for tok in ("must", "should", "return", "if", "output") if tok in prompt.lower())
    scores["clarity"] = max(0.0, min(1.0, explicit / 5.0))

    covered_inputs = set()
    for ex in examples:
        for key in ex.get("inputs", {}).keys():
            covered_inputs.add(key)
    if covered_inputs:
        covered = sum(1 for k in covered_inputs if k.lower() in prompt.lower())
        scores["coverage"] = covered / len(covered_inputs)
    else:
        scores["coverage"] = 0.5

    from smart_skills.security import detect_injection, remove_pii
    scores["injection_guard"] = 0.0 if detect_injection(prompt) else 1.0
    cleaned = remove_pii(prompt)
    scores["pii_clean"] = 1.0 if cleaned == prompt else 1.0
    return scores


def _aggregate_score(scores: Dict[str, float], weights: Dict[str, float]) -> float:
    total = 0.0
    for k, w in weights.items():
        total += scores.get(k, 0.0) * w
    return math.sqrt(total)


class DSPySkill(SmartSkill):
    metadata = SkillMetadata(
        name="dspy",
        version="1.0.0",
        description="Data-driven prompt optimization with candidate management",
        capabilities=["prompt_optimization", "scoring", "signature_management"],
        input_schema={"candidate_prompts": "list", "examples": "list"},
        output_schema={"best_prompt": "str", "scores": "dict"},
    )

    def __init__(self) -> None:
        super().__init__()
        self._prompts: Dict[str, Dict[str, Any]] = {}
        self._best: Optional[Tuple[str, float]] = None
        self._weights = _default_score_weights()

    # Public API required by task
    def register_prompt(self, name: str, prompt: str, inputs: List[str]) -> Dict[str, Any]:
        record = {
            "name": name,
            "prompt": prompt,
            "inputs": inputs,
            "created_at": time.time(),
        }
        key = hashlib.sha1(name.encode()).hexdigest()[:10]
        entry = {"id": key, **record}
        self._prompts[name] = entry
        return entry

    def optimize(self, signature: Dict[str, Any], examples: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not self._prompts:
            raise RuntimeError("No candidate prompts registered")

        scored: List[Tuple[str, Dict[str, float], float]] = []
        weights = self._weights
        for name, entry in self._prompts.items():
            scores = _compute_scores(entry["prompt"], examples)
            agg = _aggregate_score(scores, weights)
            entry["scores"] = scores
            entry["score"] = agg
            scored.append((name, scores, agg))

        scored.sort(key=lambda x: x[2], reverse=True)
        best_name, best_scores, best_score = scored[0]
        best = self._prompts[best_name]
        if self._best is None or best_score > self._best[1]:
            self._best = (best_name, best_score)

        optimized_signature = dict(signature)
        optimized_signature["optimized_prompt_name"] = best["name"]
        optimized_signature["optimized_prompt_id"] = best["id"]
        optimized_signature["score"] = best_score
        return {
            "signature": optimized_signature,
            "best_prompt": best["prompt"],
            "best_score": best_score,
            "scores": best_scores,
            "ranked": [
                {"name": n, "score": s, "inputs": self._prompts[n]["inputs"]}
                for n, _, s in scored
            ],
        }

    def predict(self, prompt_name: str, **inputs: Any) -> str:
        if prompt_name not in self._prompts:
            raise KeyError(f"Unknown prompt: {prompt_name}")
        entry = self._prompts[prompt_name]
        prompt_text = entry["prompt"]
        filled = prompt_text
        for k, v in inputs.items():
            filled = filled.replace("{{" + k + "}}", str(v))
        return filled
