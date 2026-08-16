"""Smart Skill: aeo_ranking — Answer Engine Optimization ranking & analysis system.

AEO concepts targeted:
- Question-answer pattern matching (QA density)
- Structured data / schema readiness
- Direct answer extraction feasibility
- Entity usage scoring (people, places, concepts)
- Voice-sentence naturalness
- AI-friendly content structure (concise headers, lists, summaries)
- Source citation/reference scoring
- Contextual completeness
"""
from __future__ import annotations

import json
import logging
import math
import os
import re
import time
from typing import Any, Dict, List, Optional, Tuple

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult
from smart_skills.config import get_config
from smart_skills.metrics import record_call

try:
    import structlog
    log = structlog.get_logger("aeo_ranking_skill")
except Exception:
    log = logging.getLogger("aeo_ranking_skill")

# --- Internal helpers -------------------------------------------------------


def _score_qa_density(text: str) -> Tuple[float, Dict[str, Any]]:
    """Q&A density: how many question phrases and direct answers."""
    qmarks = text.count("?")
    q_words = len(re.findall(r"(?i)\b(who|what|where|when|why|how|which|does|is it|can you|tell me)\b", text))
    sentences = re.split(r"[.!?]+", text)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 10]
    total = len(sentences) if sentences else 1
    q_total = qmarks + q_words
    density = min(1.0, q_total / max(total, 1) * 2.0)
    detail = {"question_marks": qmarks, "question_words": q_words, "total_sentences": total, "q_per_sentence": round(q_total / total, 3)}
    return density, detail


def _score_answer_directness(text: str) -> Tuple[float, Dict[str, Any]]:
    """How directly it starts with answers vs fluff."""
    lines = [l.strip() for l in text.splitlines() if len(l.strip()) > 20]
    if not lines:
        return 0.0, {"error": "no_content"}
    direct_starts = ["is", "are", "was", "were", "the", "to", "you can", "use", "this", "in order", "because", "yes", "no"]
    total = len(lines)
    direct_count = sum(1 for l in lines[:5] if any(l.lower().startswith(s) for s in direct_starts))
    score = min(1.0, direct_count / 3.0)
    detail = {"direct_first_lines": direct_count, "lines_checked": min(total, 5), "score": score}
    return score, detail


def _score_header_structure(text: str) -> Tuple[float, Dict[str, Any]]:
    """Well-structured with markdown headers."""
    headers = re.findall(r"^(#{1,6})\s+", text, re.MULTILINE)
    total = len(headers)
    if total == 0:
        return 0.0, {"headers": 0, "message": "no_headers"}
    levels = [len(h) for h in headers]
    has_h1 = 1 in levels
    has_h2 = 2 in levels
    has_h3 = 3 in levels
    hierarchy_score = 0.0
    if has_h1 and has_h2:
        hierarchy_score = 0.5
    if has_h1 and has_h2 and has_h3:
        hierarchy_score = 1.0
    # distribution: headers spread across text
    positions = [m.start() for m in re.finditer(r"^(#{1,6})\s+", text, re.MULTILINE)]
    if len(positions) > 1:
        gaps = [positions[i + 1] - positions[i] for i in range(len(positions) - 1)]
        evenness = 1.0 - min(1.0, max(gaps) / max(len(text), 1) * 3)
    else:
        evenness = 0.5
    detail = {"header_count": total, "has_h1": has_h1, "has_h2": has_h2, "has_h3": has_h3, "hierarchy_score": hierarchy_score, "evenness": round(evenness, 3)}
    return round((hierarchy_score * 0.6 + evenness * 0.4), 3), detail


def _score_structured_data(text: str) -> Tuple[float, Dict[str, Any]]:
    """JSON-LD / schema / FAQ structured presence."""
    jsonld = len(re.findall(r"(?i)application/ld\+json|@context|@type|\"@graph\"", text))
    schema = len(re.findall(r"(?i)\bSchema\.org\b|\"@type\"\s*:\s*\"|\"name\"|\"description\"", text))
    faq = len(re.findall(r"(?i)faq|frequently asked|q:|a:", text))
    combined = jsonld + schema + faq
    score = min(1.0, combined / 5.0)
    detail = {"jsonld_hits": jsonld, "schema_hits": schema, "faq_hits": faq}
    return score, detail


def _score_entity_density(text: str) -> Tuple[float, Dict[str, Any]]:
    """Named entities per 100 words."""
    words = re.findall(r"\b\w+\b", text)
    total_w = len(words) if words else 1
    # simple entity detection: capitalized words excluding sentence start
    # capital words not at line start
    lines = text.splitlines()
    entities: List[str] = []
    for line in lines:
        tokens = line.split()
        for t in tokens[1:]:
            t_clean = t.strip("'\".,;:!?()[]{}")
            if len(t_clean) > 1 and t_clean[0].isupper():
                entities.append(t_clean)
    entity_count = len(set(entities))
    density = min(1.0, entity_count / max(total_w / 100, 1) * 2.0)
    detail = {"unique_entities": entity_count, "total_words": total_w, "entities_per_100": round(entity_count / max(total_w / 100, 1), 2)}
    return density, detail


def _score_sentence_naturalness(text: str) -> Tuple[float, Dict[str, Any]]:
    """Average sentence length — natural for voice/listening."""
    sentences = re.split(r"[.!?]+", text)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 5]
    if not sentences:
        return 0.5, {"avg_words": 0, "message": "no_sentences"}
    word_counts = [len(s.split()) for s in sentences]
    avg_words = sum(word_counts) / len(sentences)
    if 10 <= avg_words <= 22:
        naturalness = 1.0
    elif avg_words < 7 or avg_words > 35:
        naturalness = 0.3
    else:
        naturalness = max(0.3, 1.0 - abs(avg_words - 16) / 20.0)
    detail = {"avg_words_per_sentence": round(avg_words, 1), "short_sentences": sum(1 for w in word_counts if w < 8), "long_sentences": sum(1 for w in word_counts if w > 28)}
    return round(naturalness, 3), detail


def _score_bullet_usage(text: str) -> Tuple[float, Dict[str, Any]]:
    """Bullet/numbered lists — AI answer engines prefer them."""
    bullets = len(re.findall(r"^\s*[\-\*\+]\s", text, re.MULTILINE))
    numbers = len(re.findall(r"^\s*\d+\.\s", text, re.MULTILINE))
    total = bullets + numbers
    score = min(1.0, total / 8.0)
    detail = {"bullet_lines": bullets, "numbered_lines": numbers, "total_list_items": total}
    return score, detail


def _score_citation_quality(text: str) -> Tuple[float, Dict[str, Any]]:
    """Citations, sources, reference links."""
    links = len(re.findall(r"https?://\S+", text))
    brackets = len(re.findall(r"\[(?:\d+|source|citation)\]|\(.*?\)", text))
    total = links + brackets
    score = min(1.0, total / 5.0)
    detail = {"links": links, "citations": brackets}
    return score, detail


def _score_context_completeness(text: str) -> Tuple[float, Dict[str, Any]]:
    """Completeness: does it fully answer without external reading."""
    words = len(re.findall(r"\b\w+\b", text))
    if words < 50:
        return 0.2, {"words": words, "level": "too_short"}
    if words < 150:
        return 0.5, {"words": words, "level": "short"}
    if words < 500:
        return 0.7, {"words": words, "level": "adequate"}
    if words < 1500:
        return 0.9, {"words": words, "level": "comprehensive"}
    return 1.0, {"words": words, "level": "thorough"}


# --- Dimension definitions --------------------------------------------------

_DIMENSIONS = [
    {"name": "qa_density", "label": "Q&A Density", "weight": 0.15, "fn": _score_qa_density, "desc": "Question phrases and direct answer patterns"},
    {"name": "answer_directness", "label": "Answer Directness", "weight": 0.10, "fn": _score_answer_directness, "desc": "Content starts directly with answer (no fluff)"},
    {"name": "header_structure", "label": "Header Structure", "weight": 0.10, "fn": _score_header_structure, "desc": "Well-organized headers with hierarchy"},
    {"name": "structured_data", "label": "Structured Data", "weight": 0.10, "fn": _score_structured_data, "desc": "Schema, JSON-LD, FAQ markup"},
    {"name": "entity_density", "label": "Entity Density", "weight": 0.10, "fn": _score_entity_density, "desc": "Named entities per 100 words"},
    {"name": "sentence_naturalness", "label": "Sentence Naturalness", "weight": 0.15, "fn": _score_sentence_naturalness, "desc": "Conversational sentence lengths (10-22 words)"},
    {"name": "bullet_usage", "label": "Bullet/List Usage", "weight": 0.10, "fn": _score_bullet_usage, "desc": "Lists preferred by AI answer engines"},
    {"name": "citation_quality", "label": "Citation Quality", "weight": 0.10, "fn": _score_citation_quality, "desc": "Source links and citations"},
    {"name": "context_completeness", "label": "Context Completeness", "weight": 0.10, "fn": _score_context_completeness, "desc": "Content stands alone without external reading"},
]

_THRESHOLD_MAP = [
    (0.8, "Excellent", "AEO-ready"),
    (0.6, "Good", "Minor optimizations needed"),
    (0.4, "Fair", "Moderate improvements needed"),
    (0.2, "Poor", "Significant rework needed"),
    (0.0, "Very Poor", "Not AEO-compatible"),
]

_SUGGESTIONS = [
    "Add more question-answer pairs (QA density is low)",
    "Start content with direct answer (avoid fluff introductions)",
    "Add hierarchical headers with H1 → H2 → H3 structure",
    "Include structured data markup (JSON-LD or Schema.org)",
    "Increase mention of named entities (citations, names, concepts)",
    "Vary sentence length to 10-22 words per sentence for voice-readiness",
    "Add bullet or numbered lists for scannable answers",
    "Include source citations and reference links",
    "Expand content length for standalone completeness (200+ words minimum)",
    "Front-load most important answers in the first 100 words",
    "Add FAQ section with Q: / A: patterns",
    "Use bold (**) for key terms — AI models weigh bold as emphasis",
    "Keep paragraphs under 4 sentences for digestibility",
]


# --- Skill class -------------------------------------------------------------


class AEORankingSkill(SmartSkill):
    metadata = SkillMetadata(
        name="aeo_ranking",
        version="1.0.0",
        description="Answer Engine Optimization: rank content for ChatGPT, Perplexity, Google AI Overviews, Bing AI readiness",
        capabilities=["rank", "analyze", "suggest", "compare"],
    )

    _REPORT_STORE = "/opt/data/quickkitai_mvp/smart_skills/aeo_reports.json"

    def __init__(self) -> None:
        super().__init__()
        self._reports: Dict[str, List[Dict[str, Any]]] = {}
        self._load_reports(self._REPORT_STORE)

    def rank(self, content_id: str, text: str) -> SkillResult:
        """Full AEO report: dimension scores + weighted total + grade + suggestions."""
        def _run() -> Dict[str, Any]:
            text_s = str(text)
            if len(text_s.split()) < 10:
                return {"ok": False, "error": "content_too_short", "word_count": len(text_s.split())}

            dims: List[Dict[str, Any]] = []
            weighted_sum = 0.0
            max_weight = 0.0
            issues: List[str] = []

            for dim in _DIMENSIONS:
                raw_score, detail = dim["fn"](text_s)
                score = max(0.0, min(1.0, raw_score))
                contribution = score * dim["weight"]
                weighted_sum += contribution
                max_weight += dim["weight"]
                dims.append({
                    "name": dim["name"],
                    "label": dim["label"],
                    "score": round(score, 3),
                    "weight": dim["weight"],
                    "contribution": round(contribution, 3),
                    "detail": detail,
                    "desc": dim["desc"],
                })
                if score < 0.5:
                    issues.append(dim["label"])

            total_score = round(weighted_sum / max_weight if max_weight > 0 else 0.0, 4)
            grade, grade_desc = "Unknown", ""
            for thr, g, desc in _THRESHOLD_MAP:
                if total_score >= thr:
                    grade, grade_desc = g, desc
                    break

            suggestions: List[str] = []
            if total_score < 0.8:
                needs = [d["label"] for d in dims if d["score"] < 0.5]
                for need in needs:
                    for sg in _SUGGESTIONS:
                        if any(kw in sg.lower() for kw in need.lower().split()[:2]):
                            suggestions.append(sg)
                suggestions = suggestions[:5] or [_SUGGESTIONS[0]]

            record = {
                "content_id": str(content_id),
                "total_score": total_score,
                "grade": grade,
                "grade_description": grade_desc,
                "dimensions": dims,
                "issues": issues,
                "suggestions": suggestions,
                "word_count": len(text_s.split()),
                "character_count": len(text_s),
                "timestamp": time.time(),
            }
            self._reports.setdefault(str(content_id), []).append(record)
            self._save_reports(self._REPORT_STORE)
            record_call(skill="aeo_ranking", action="rank", success=True)
            return record

        return self._execute_with_retry("rank", _run)

    def compare(self, content_ids: List[str]) -> SkillResult:
        """Compare AEO scores of multiple previously-ranked content IDs."""
        def _run() -> Dict[str, Any]:
            comparison: List[Dict[str, Any]] = []
            for cid in content_ids:
                reports = self._reports.get(str(cid))
                if reports:
                    comparison.append(reports[-1])
            return {"count": len(comparison), "compared": [r["content_id"] for r in comparison],
                    "best": max(comparison, key=lambda x: x["total_score"])["content_id"] if comparison else None,
                    "reports": comparison}

        return self._execute_with_retry("compare", _run)

    def optimize_suggestion(self, content_id: str, text: str) -> SkillResult:
        """Get focused optimization prompt for AEO improvement."""
        def _run() -> Dict[str, Any]:
            ranking = self.rank(content_id + "_optimize", text)
            data = ranking.data
            if isinstance(data, dict) and data.get("ok") is False:
                return data
            if isinstance(data, dict):
                suggestions = data.get("suggestions", [])
                weakest = data.get("issues", [])[:3]
                return {
                    "content_id": str(content_id),
                    "weakest_areas": weakest,
                    "optimization_prompt": "Improve content AEO:\n" + "\n".join(f"- {sg}" for sg in suggestions),
                    "current_score": data.get("total_score"),
                }
            return {"content_id": str(content_id), "error": "unexpected_rank_format"}

        return self._execute_with_retry("optimize_suggestion", _run)

    def scrape_rank(self, content_id: str, url: str) -> SkillResult:
        """Rank content from a URL by extracting text."""
        def _run() -> Dict[str, Any]:
            try:
                from urllib.request import urlopen
                import html2text
                with urlopen(url, timeout=15) as resp:
                    raw = resp.read().decode("utf-8", errors="replace")
                converter = html2text.HTML2Text()
                converter.ignore_links = False
                converter.body_width = 0
                text = converter.handle(raw)
                return self.rank(content_id, text).data
            except ImportError:
                return {"ok": False, "error": "html2text_not_installed"}
            except Exception as exc:
                return {"ok": False, "error": str(exc)[:200]}

        return self._execute_with_retry("scrape_rank", _run)

    def _save_reports(self, path: str) -> None:
        try:
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(self._reports, fh)
        except Exception:
            pass

    def _load_reports(self, path: str) -> None:
        try:
            with open(path, "r", encoding="utf-8") as fh:
                self._reports = json.load(fh)
        except Exception:
            self._reports = {}
