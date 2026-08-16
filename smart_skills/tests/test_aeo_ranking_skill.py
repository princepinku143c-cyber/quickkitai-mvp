"""Tests for AEO Ranking Skill."""
import pytest
from smart_skills.skills.aeo_ranking_skill import AEORankingSkill
from smart_skills.skills.aeo_ranking_skill import _score_qa_density, _score_answer_directness, _score_header_structure, _score_entity_density, _score_bullet_usage, _score_citation_quality


def test_aeo_instantiation():
    s = AEORankingSkill()
    assert s.metadata.name == "aeo_ranking"


def test_aeo_rank_short_content():
    s = AEORankingSkill()
    r = s.rank("test1", "Hi there")
    assert r.success is True
    d = r.data
    if isinstance(d, dict):
        assert d.get("ok") is False


def test_aeo_rank_full():
    text = """# What is Answer Engine Optimization?

Yes, AEO is the practice of optimizing content for AI-driven answer engines.

## Key Components
- Structured data markup
- Direct answer formatting
- Q&A pattern density

## Why It Matters
AI answer engines prioritize concise, authoritative, well-structured content.
According to Gartner, AI search will grow 50% by 2027.
[context link] https://example.com

### FAQ
Q: How does AEO differ from SEO?
A: AEO targets AI answer engines while SEO targets traditional search.
"""
    s = AEORankingSkill()
    r = s.rank("test2", text)
    assert r.success is True
    d = r.data
    if isinstance(d, dict):
        assert isinstance(d.get("total_score"), float)
        assert 0 < d["total_score"] <= 1
        assert "grade" in d
        assert "dimensions" in d
        assert len(d["dimensions"]) == 9


def test_aeo_dimension_scoring():
    qd, det = _score_qa_density("Who? What? Where? How many questions are here?")
    assert qd > 0.6
    assert det["question_marks"] >= 3

    ad, _ = _score_answer_directness("the answer is clear. Are you sure?")
    assert ad > 0.3

    hs, _ = _score_header_structure("# A\n## B\n### C\n## D")
    assert hs >= 0.5

    ed, _ = _score_entity_density("Apple hired Tim Cook in California near San Francisco.")
    assert ed > 0.0

    bu, _ = _score_bullet_usage("- a\n- b\n- c\n1. d\n2. e")
    assert bu > 0.5

    cq, _ = _score_citation_quality("See https://example.com for [1] details.")
    assert cq > 0.3


def test_aeo_compare():
    s = AEORankingSkill()
    s.rank("a", "What is AEO? It's important because it helps content rank.")
    s.rank("b", "A detailed guide about AEO optimization strategies for ranking in AI search engines. Yes, it works well.")
    r = s.compare(["a", "b"])
    assert r.success is True
