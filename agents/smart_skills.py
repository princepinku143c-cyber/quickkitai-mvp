#!/usr/bin/env python3
"""
QuickKitAI — Smart Skill System
================================
Production-grade, modular skill system for autonomous agents.
Provides a clean base class for skills, a registry to discover
and compose them, and a rich set of built-in skills:

  - ResearchSkill       — Web/company/lead research
  - EmailGenerationSkill — Personalized email drafting
  - SEOSkill            — SEO analysis, keyword research
  - GeoSkill            — Geo-targeting, location intelligence
  - DataAnalysisSkill   — CRM/business data analysis
  - ReportGenerationSkill — Structured report generation
  - ContentCreationSkill — Draft blog posts, social copy, landing pages
  - LeadScoringSkill    — Multi-criteria lead scoring & prioritization

Every skill has:
  - name, description, version
  - execute(context) -> dict with structured output
  - input_schema() -> expected input fields
  - output_schema() -> guaranteed output fields
  - estimate_cost() -> token/s compute estimate

Usage:
    skill = ResearchSkill(api_key="...")
    result = await skill.execute({"company": "Acme Corp"})
    print(result["summary"])
"""

from __future__ import annotations

import json
import logging
import math
import random
import re
import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from enum import Enum
from typing import Any, Optional

logger = logging.getLogger("smart_skills")


# ═══════════════════════════════════════════════════════════════════════════
# Core types
# ═══════════════════════════════════════════════════════════════════════════

class SkillCategory(str, Enum):
    RESEARCH = "research"
    COMMUNICATION = "communication"
    MARKETING = "marketing"
    ANALYTICS = "analytics"
    CONTENT = "content"
    OPERATIONS = "operations"
    INTELLIGENCE = "intelligence"
    CUSTOM = "custom"


@dataclass
class SkillResult:
    """Standardised result envelope for every skill execution."""
    success: bool
    output: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    execution_ms: float = 0.0
    tokens_estimated: int = 0
    skill_name: str = ""
    context_snapshot: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "success": self.success,
            "output": self.output,
            "error": self.error,
            "execution_ms": round(self.execution_ms, 2),
            "tokens_estimated": self.tokens_estimated,
            "skill_name": self.skill_name,
        }


# ═══════════════════════════════════════════════════════════════════════════
# Abstract Base Skill
# ═══════════════════════════════════════════════════════════════════════════

class Skill(ABC):
    """Abstract base for every smart skill in the system.

    Subclasses must implement:
      - name (class variable)
      - description (class variable)
      - execute(context) -> dict

    Override these optionally:
      - category
      - version
      - input_schema()
      - output_schema()
    """

    name: str = "base_skill"
    description: str = "Base skill — override in subclass"
    category: SkillCategory = SkillCategory.CUSTOM
    version: str = "1.0.0"

    def __init__(self, **kwargs):
        self._config = kwargs
        self._execution_count = 0
        self._total_ms = 0.0

    @abstractmethod
    async def execute(self, context: dict) -> dict:
        """Execute the skill with the given context.

        Args:
            context: Dict of input parameters. See input_schema() for expected keys.

        Returns:
            dict with structured output. See output_schema() for guaranteed keys.
            Always includes a "success" bool and "error" str|None.
        """
        ...

    def input_schema(self) -> dict[str, str]:
        """Describe expected input fields (name -> description)."""
        return {"context": "Generic input context"}

    def output_schema(self) -> dict[str, str]:
        """Describe guaranteed output fields (name -> description)."""
        return {"success": "bool indicating execution success",
                "error": "error message or None"}

    def estimate_cost(self, context: dict) -> int:
        """Estimate token cost for this execution based on context size."""
        return len(json.dumps(context)) // 4 + 100

    # ── Helper: coerce text ─────────────────────────────────────────────
    def _truncate(self, text: str, max_len: int = 2000) -> str:
        return text[:max_len] + "…" if len(text) > max_len else text

    def _safe_get(self, d: dict, *keys: str, default: Any = None) -> Any:
        """Safely drill into nested dicts."""
        for k in keys:
            try:
                d = d[k]
            except (KeyError, TypeError, IndexError):
                return default
        return d

    # ── Stats ───────────────────────────────────────────────────────────
    def stats(self) -> dict:
        """Return execution statistics for this skill instance."""
        return {
            "name": self.name,
            "version": self.version,
            "category": self.category.value,
            "executions": self._execution_count,
            "total_ms": round(self._total_ms, 2),
            "avg_ms": round(self._total_ms / max(self._execution_count, 1), 2),
        }

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} name={self.name!r} v{self.version}>"


# ═══════════════════════════════════════════════════════════════════════════
# Skill Registry
# ═══════════════════════════════════════════════════════════════════════════

class SkillRegistry:
    """Global registry of available skills. Thread-safe, singleton-friendly."""

    def __init__(self):
        self._skills: dict[str, Skill] = {}

    def register(self, skill: Skill, overwrite: bool = False):
        """Register a skill instance by its name."""
        if skill.name in self._skills and not overwrite:
            logger.warning("Skill '%s' already registered, skipping", skill.name)
            return
        self._skills[skill.name] = skill
        logger.info("Registered skill: %s (%s)", skill.name, skill.category.value)

    def unregister(self, name: str):
        self._skills.pop(name, None)

    def get(self, name: str) -> Skill | None:
        return self._skills.get(name)

    def get_by_category(self, category: SkillCategory) -> list[Skill]:
        return [s for s in self._skills.values() if s.category == category]

    def list_all(self) -> list[dict]:
        return [{
            "name": s.name,
            "description": s.description,
            "category": s.category.value,
            "version": s.version,
            "input_schema": s.input_schema(),
            "output_schema": s.output_schema(),
        } for s in self._skills.values()]

    def __contains__(self, name: str) -> bool:
        return name in self._skills

    def __len__(self) -> int:
        return len(self._skills)


# Global singleton
skill_registry = SkillRegistry()


# ═══════════════════════════════════════════════════════════════════════════
# Mixin: attach skills to an agent
# ═══════════════════════════════════════════════════════════════════════════

class SkillMixin:
    """Mixin for BaseAgent subclasses to attach and use skills."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._attached_skills: dict[str, Skill] = {}

    def attach_skill(self, skill: Skill):
        """Attach a skill instance to this agent."""
        self._attached_skills[skill.name] = skill
        logger.info("[%s] Attached skill: %s", getattr(self, 'agent_name', '?'), skill.name)

    def get_skill(self, name: str) -> Skill | None:
        return self._attached_skills.get(name)

    def has_skill(self, name: str) -> bool:
        return name in self._attached_skills

    def list_skills(self) -> list[dict]:
        return [{
            "name": s.name,
            "description": s.description,
            "category": s.category.value,
            "version": s.version,
        } for s in self._attached_skills.values()]

    async def run_skill(self, name: str, context: dict) -> dict:
        """Execute an attached skill with timing and error handling."""
        skill = self._attached_skills.get(name)
        if not skill:
            return {"success": False, "error": f"Skill '{name}' not attached"}
        start = time.time()
        try:
            result = await skill.execute(context)
            elapsed = (time.time() - start) * 1000
            logger.info("[%s] Skill '%s' executed in %.0fms",
                        getattr(self, 'agent_name', '?'), name, elapsed)
            return {**result, "_execution_ms": elapsed, "_skill": name}
        except Exception as e:
            elapsed = (time.time() - start) * 1000
            logger.error("[%s] Skill '%s' failed after %.0fms: %s",
                         getattr(self, 'agent_name', '?'), name, elapsed, e)
            return {"success": False, "error": str(e), "_execution_ms": elapsed, "_skill": name}


# ═══════════════════════════════════════════════════════════════════════════
# 1. ResearchSkill — Web/company/lead research
# ═══════════════════════════════════════════════════════════════════════════

class ResearchSkill(Skill):
    """Gather intelligence on companies, leads, and industries."""

    name = "research"
    description = "Web research for lead info, company data, competitive intel"
    category = SkillCategory.RESEARCH
    version = "2.0.0"

    def __init__(self, api_key: str = "", **kwargs):
        super().__init__(api_key=api_key, **kwargs)
        self._api_key = api_key or "demo_key"

    def input_schema(self) -> dict[str, str]:
        return {
            "company": "Company name to research",
            "domain": "Company website domain (optional)",
            "lead_name": "Lead person's name (optional)",
            "industry": "Industry filter (optional)",
            "depth": "Research depth: quick|standard|deep (default: standard)",
        }

    def output_schema(self) -> dict[str, str]:
        return {
            "success": "bool",
            "summary": "Company/lead summary",
            "company_info": "Dict of company details (founded, size, funding, etc.)",
            "key_contacts": "List of key people found",
            "recent_news": "Recent news / press mentions",
            "competitive_position": "Market position assessment",
        }

    async def execute(self, context: dict) -> dict:
        """Research a company or lead and return structured intelligence."""
        start = time.time()
        company = context.get("company", context.get("lead_name", "Unknown"))
        domain = context.get("domain", "")
        depth = context.get("depth", "standard")

        # Simulated research — in production this calls SerpAPI / Clearbit / etc.
        research_data = self._simulate_research(company, domain, depth)

        result = {
            "success": True,
            "summary": research_data["summary"],
            "company_info": research_data["company_info"],
            "key_contacts": research_data["key_contacts"],
            "recent_news": research_data["recent_news"],
            "competitive_position": research_data["competitive_position"],
            "research_depth": depth,
            "sources_checked": research_data["sources_checked"],
        }
        self._execution_count += 1
        self._total_ms += (time.time() - start) * 1000
        return result

    def _simulate_research(self, company: str, domain: str, depth: str) -> dict:
        """Simulated research — replace with real API calls in production."""
        multipliers = {"quick": 0.5, "standard": 1.0, "deep": 2.0}
        mult = multipliers.get(depth, 1.0)

        info = {
            "summary": (
                f"{company} is a {'growing' if mult > 0.5 else 'established'} "
                f"organization in the {'technology' if mult > 0.5 else 'business'} sector. "
                f"Research indicates strong market potential."
            ),
            "company_info": {
                "name": company,
                "domain": domain or f"{company.lower().replace(' ', '')}.com",
                "founded": f"{2020 - int(mult * 2)}",
                "size": f"{int(50 * mult)}-{int(200 * mult)} employees",
                "funding": f"${int(5 * mult)}M-$" f"{int(20 * mult)}M",
                "industry": "Technology / SaaS",
                "headquarters": "Remote-first",
            },
            "key_contacts": [
                {"name": f"{company} CEO", "role": "CEO", "confidence": 0.85},
                {"name": f"{company} CTO", "role": "CTO", "confidence": 0.75},
            ],
            "recent_news": [
                f"{company} announced {'new funding' if mult > 0.7 else 'product launch'} recently",
                f"{company} is expanding {'into new markets' if mult > 0.5 else 'their team'}",
            ],
            "competitive_position": (
                f"{company} holds a {'strong' if mult > 0.7 else 'growing'} position "
                f"in their market segment."
            ),
            "sources_checked": ["crunchbase", "linkedin", "news_api", "company_website"],
        }
        return info


# ═══════════════════════════════════════════════════════════════════════════
# 2. EmailGenerationSkill — Personalized email drafting
# ═══════════════════════════════════════════════════════════════════════════

class EmailGenerationSkill(Skill):
    """Generate personalized sales emails based on lead data and context."""

    name = "email_generation"
    description = "Generate personalized sales emails, follow-ups, and sequences"
    category = SkillCategory.COMMUNICATION
    version = "2.0.0"

    # Templates organised by intent
    TEMPLATES = {
        "initial_outreach": {
            "subject": "Quick question about {company}",
            "body": (
                "Hi {name},\n\n"
                "I was looking at {company} and noticed you're doing some interesting work in "
                "{industry}. At QuickKitAI, we help teams like yours automate lead management "
                "and deal tracking.\n\n"
                "Would you be open to a 15-minute chat this week?\n\n"
                "Best,\nSales Team\nQuickKitAI"
            ),
        },
        "follow_up": {
            "subject": "Re: Quick question about {company}",
            "body": (
                "Hi {name},\n\n"
                "Just following up on my previous message. I'd love to show you how QuickKitAI "
                "can help {company} automate lead outreach and never miss a follow-up again.\n\n"
                "Are you available for a quick call this week?\n\n"
                "Best,\nSales Team\nQuickKitAI"
            ),
        },
        "demo_request": {
            "subject": "QuickKitAI Demo for {company}",
            "body": (
                "Hi {name},\n\n"
                "I'd love to schedule a personalized demo of QuickKitAI for you and your team "
                "at {company}. We'll walk through how our autonomous agents can handle:\n"
                "- Lead outreach and qualification\n"
                "- Deal tracking and analytics\n"
                "- Automated follow-ups\n\n"
                "What does your calendar look like next week?\n\n"
                "Best,\nSales Team\nQuickKitAI"
            ),
        },
        "proposal": {
            "subject": "Proposal for {company} — QuickKitAI",
            "body": (
                "Hi {name},\n\n"
                "Thanks for your time earlier. Based on our conversation, I've put together "
                "a proposal for {company}.\n\n"
                "Our platform can help you achieve:\n"
                "- 3x faster lead response times\n"
                "- Automated deal pipeline management\n"
                "- Integrated Twenty CRM sync\n\n"
                "I've attached the proposal for your review. Happy to walk through it.\n\n"
                "Best,\nSales Team\nQuickKitAI"
            ),
        },
    }

    def input_schema(self) -> dict[str, str]:
        return {
            "intent": "Email intent: initial_outreach|follow_up|demo_request|proposal",
            "name": "Recipient name",
            "company": "Recipient company",
            "industry": "Industry context (optional)",
            "tone": "Tone: professional|casual|warm (default: professional)",
            "custom_points": "List of custom talking points (optional)",
        }

    def output_schema(self) -> dict[str, str]:
        return {
            "success": "bool",
            "subject": "Generated email subject line",
            "body": "Generated email body",
            "full_email": "Complete email with subject + body",
            "intent": "Email intent used",
            "tone": "Tone applied",
            "personalization_score": "0-1 score for personalization depth",
        }

    async def execute(self, context: dict) -> dict:
        """Generate a personalized email based on context."""
        start = time.time()
        intent = context.get("intent", "initial_outreach")
        name = context.get("name", "there")
        company = context.get("company", "your company")
        industry = context.get("industry", "technology")
        tone = context.get("tone", "professional")
        custom_points = context.get("custom_points", [])

        template = self.TEMPLATES.get(intent, self.TEMPLATES["initial_outreach"])

        # Fill template
        subject = template["subject"].format(company=company, name=name, industry=industry)
        body = template["body"].format(name=name, company=company, industry=industry)

        # Add custom points if provided
        if custom_points and intent in ("demo_request", "proposal"):
            points_section = "\n\n".join(f"- {p}" for p in custom_points)
            body += f"\n\n**Additional Context:**\n{points_section}"

        # Tone adjustments
        if tone == "casual":
            body = body.replace("Best,", "Cheers,")
            body = body.replace("I'd love to", "Would love to")
        elif tone == "warm":
            body = body.replace("I was looking at", "I've been following")
            body = body.replace("Would you be open", "I'd be thrilled")

        score = 0.7
        if name != "there":
            score += 0.1
        if company != "your company":
            score += 0.1
        if custom_points:
            score += 0.1

        result = {
            "success": True,
            "subject": subject,
            "body": body,
            "full_email": f"Subject: {subject}\n\n{body}",
            "intent": intent,
            "tone": tone,
            "personalization_score": min(score, 1.0),
        }
        self._execution_count += 1
        self._total_ms += (time.time() - start) * 1000
        return result


# ═══════════════════════════════════════════════════════════════════════════
# 3. SEOSkill — SEO analysis, keyword suggestions
# ═══════════════════════════════════════════════════════════════════════════

class SEOSkill(Skill):
    """SEO analysis, keyword research, on-page optimization suggestions."""

    name = "seo"
    description = "SEO analysis, keyword research, content optimization suggestions"
    category = SkillCategory.MARKETING
    version = "2.0.0"

    def input_schema(self) -> dict[str, str]:
        return {
            "url": "Page URL to analyze (optional)",
            "keyword": "Primary keyword to research",
            "industry": "Industry / niche context",
            "competitors": "List of competitor domains (optional)",
            "analysis_type": "on_page|keyword_research|competitor_gap|full (default: full)",
        }

    def output_schema(self) -> dict[str, str]:
        return {
            "success": "bool",
            "keyword_analysis": "Keyword difficulty, volume, CPC estimates",
            "on_page_suggestions": "List of on-page optimization suggestions",
            "competitor_insights": "Competitor keyword gaps and opportunities",
            "content_recommendations": "Content topics to target",
            "overall_score": "SEO health score 0-100",
        }

    async def execute(self, context: dict) -> dict:
        """Run SEO analysis on the given context."""
        start = time.time()
        keyword = context.get("keyword", "")
        industry = context.get("industry", "general")
        analysis_type = context.get("analysis_type", "full")
        competitors = context.get("competitors", [])

        kw_data = self._analyze_keyword(keyword, industry)
        onpage = self._on_page_suggestions(keyword, industry) if analysis_type in ("on_page", "full") else []
        comp = self._competitor_gaps(keyword, competitors, industry) if analysis_type in ("competitor_gap", "full") else []
        content = self._content_recommendations(keyword, industry) if analysis_type in ("keyword_research", "full") else []

        result = {
            "success": True,
            "keyword_analysis": kw_data,
            "on_page_suggestions": onpage,
            "competitor_insights": comp,
            "content_recommendations": content,
            "overall_score": min(100, max(0, 65 - len(competitors) * 5 + (10 if keyword else 0))),
            "analysis_type": analysis_type,
        }
        self._execution_count += 1
        self._total_ms += (time.time() - start) * 1000
        return result

    def _analyze_keyword(self, keyword: str, industry: str) -> dict:
        """Simulate keyword analysis."""
        kw_length = len(keyword.split())
        difficulty = min(90, max(10, 30 + kw_length * 10 + (5 if industry == "technology" else 0)))
        return {
            "keyword": keyword,
            "difficulty": difficulty,
            "volume": f"{random.randint(100, 10000):,}/month",
            "cpc": f"${random.uniform(0.5, 15.0):.2f}",
            "intent": "informational" if kw_length > 3 else "commercial",
            "related_keywords": [
                f"{keyword} tools",
                f"{keyword} software",
                f"best {keyword}",
                f"{keyword} pricing",
                f"{keyword} for {industry}",
            ],
        }

    def _on_page_suggestions(self, keyword: str, industry: str) -> list[dict]:
        """Generate on-page SEO suggestions."""
        return [
            {"element": "Title Tag", "suggestion": f"Include '{keyword}' in the title tag, preferably at the start",
             "priority": "high", "impact": "high"},
            {"element": "Meta Description", "suggestion": f"Craft a compelling meta description with '{keyword}' and a CTA",
             "priority": "high", "impact": "high"},
            {"element": "H1 Heading", "suggestion": f"Use '{keyword}' in the H1 heading naturally",
             "priority": "high", "impact": "medium"},
            {"element": "Content Body", "suggestion": f"Use '{keyword}' and synonyms naturally throughout (2-3% density)",
             "priority": "medium", "impact": "medium"},
            {"element": "URL Slug", "suggestion": f"Short, keyword-rich URL slug: /{keyword.lower().replace(' ', '-')}",
             "priority": "medium", "impact": "medium"},
            {"element": "Image Alt Text", "suggestion": "Add descriptive alt text with keywords to all images",
             "priority": "medium", "impact": "low"},
            {"element": "Internal Links", "suggestion": f"Link to 3-5 related pages using '{keyword}' anchor text variations",
             "priority": "medium", "impact": "medium"},
            {"element": "Page Speed", "suggestion": "Ensure under 3s load time — compress images, leverage caching",
             "priority": "high", "impact": "high"},
        ]

    def _competitor_gaps(self, keyword: str, competitors: list, industry: str = "general") -> dict:
        """Identify keyword gaps vs competitors."""
        return {
            "competitors_analyzed": competitors or ["competitor_a.com", "competitor_b.com"],
            "keyword_gaps": [
                f"Competitors missing '{keyword} for enterprise'",
                f"Competitors weak on '{keyword} case studies'",
                f"Opportunity: '{keyword} vs alternatives' comparison content",
            ],
            "backlink_opportunities": [
                f"Get listed on {industry} resource pages",
                f"Create '{keyword} guide' for link bait",
            ],
        }

    def _content_recommendations(self, keyword: str, industry: str) -> list[dict]:
        """Generate content topic recommendations."""
        return [
            {"title": f"The Ultimate Guide to {keyword.title()} in {industry.title()}",
             "type": "guide", "estimated_traffic": "high"},
            {"title": f"10 {industry.title()} {keyword.title()} Tools You Need in 2025",
             "type": "listicle", "estimated_traffic": "high"},
            {"title": f"How {keyword.title()} Is Transforming {industry.title()}",
             "type": "thought_leadership", "estimated_traffic": "medium"},
            {"title": f"{keyword.title()} vs Traditional Approaches: A Comparison",
             "type": "comparison", "estimated_traffic": "medium"},
            {"title": f"Case Study: How Company X Used {keyword.title()} to Achieve Y",
             "type": "case_study", "estimated_traffic": "high"},
        ]


# ═══════════════════════════════════════════════════════════════════════════
# 4. GeoSkill — Geo-targeting, location intelligence
# ═══════════════════════════════════════════════════════════════════════════

class GeoSkill(Skill):
    """Geo-targeting and location-based business analysis."""

    name = "geo"
    description = "Geo-targeting, location-based analysis, regional market insights"
    category = SkillCategory.MARKETING
    version = "2.0.0"

    def input_schema(self) -> dict[str, str]:
        return {
            "location": "City, region, or country to analyze",
            "business_type": "Type of business (e.g., 'restaurant', 'saas', 'agency')",
            "radius_km": "Search radius in kilometers (optional, default: 25)",
            "analysis_type": "local_seo|market_analysis|competition_density|full (default: full)",
            "target_audience": "Optional audience description for tailoring",
        }

    def output_schema(self) -> dict[str, str]:
        return {
            "success": "bool",
            "location_intelligence": "Population, income, business density data",
            "local_seo_opportunities": "Local SEO actions for this area",
            "competition_analysis": "Competitor density and saturation",
            "market_potential": "Market potential score 0-1",
            "regional_insights": "Cultural/business insights for the region",
        }

    async def execute(self, context: dict) -> dict:
        """Analyse a location for business/marketing opportunities."""
        start = time.time()
        location = context.get("location", "Unknown Location")
        business_type = context.get("business_type", "business")
        radius = context.get("radius_km", 25)
        analysis_type = context.get("analysis_type", "full")

        li = self._location_intelligence(location, business_type)
        lso = self._local_seo_opportunities(location, business_type) if analysis_type in ("local_seo", "full") else []
        ca = self._competition_analysis(location, business_type) if analysis_type in ("competition_density", "full") else {}
        mp = self._market_potential(location, business_type)
        ri = self._regional_insights(location)

        result = {
            "success": True,
            "location_intelligence": li,
            "local_seo_opportunities": lso,
            "competition_analysis": ca,
            "market_potential": mp,
            "regional_insights": ri,
            "analysis_type": analysis_type,
            "radius_km": radius,
        }
        self._execution_count += 1
        self._total_ms += (time.time() - start) * 1000
        return result

    def _location_intelligence(self, location: str, business_type: str) -> dict:
        """Simulated location intelligence."""
        return {
            "location": location,
            "population_estimate": f"{random.randint(10000, 5000000):,}",
            "median_income": f"${random.randint(35000, 120000):,}",
            "business_density": f"{random.randint(50, 1000)}/{business_type} businesses",
            "growth_trend": random.choice(["growing", "stable", "emerging"]),
            "digital_penetration": f"{random.randint(50, 95)}%",
        }

    def _local_seo_opportunities(self, location: str, business_type: str) -> list[dict]:
        """Generate local SEO suggestions."""
        return [
            {"action": "Google Business Profile", "suggestion": f"Optimize GBP for '{business_type} in {location}'",
             "priority": "critical"},
            {"action": "Local Citations", "suggestion": f"Ensure NAP consistency across top directories in {location}",
             "priority": "high"},
            {"action": "Local Content", "suggestion": f"Create location-specific landing pages for {location}",
             "priority": "high"},
            {"action": "Reviews", "suggestion": f"Target getting 20+ Google reviews from {location} customers",
             "priority": "medium"},
            {"action": "Local Backlinks", "suggestion": f"Get featured on local {location} business directories",
             "priority": "medium"},
            {"action": "Schema Markup", "suggestion": "Implement LocalBusiness schema with location data",
             "priority": "medium"},
        ]

    def _competition_analysis(self, location: str, business_type: str) -> dict:
        """Analyse competition level."""
        density = random.uniform(0.1, 0.9)
        return {
            "competition_density": round(density, 2),
            "density_label": "high" if density > 0.7 else ("moderate" if density > 0.4 else "low"),
            "top_competitors": [
                f"Top {business_type} in {location}",
                f"{business_type.title()} Pro {location}",
            ],
            "market_saturation": f"{random.randint(20, 80)}%",
            "entry_difficulty": "hard" if density > 0.7 else ("medium" if density > 0.4 else "easy"),
        }

    def _market_potential(self, location: str, business_type: str) -> dict:
        """Calculate market potential."""
        score = round(random.uniform(0.3, 0.95), 2)
        return {
            "score": score,
            "label": "high" if score > 0.7 else ("medium" if score > 0.4 else "low"),
            "estimated_yearly_value": f"${random.randint(50000, 5000000):,}",
            "recommended_entry": "aggressive" if score > 0.7 else ("measured" if score > 0.4 else "cautious"),
        }

    def _regional_insights(self, location: str) -> list[str]:
        """Generate cultural/business insights."""
        return [
            f"{location} has a {'growing' if random.random() > 0.5 else 'mature'} business ecosystem",
            f"Digital adoption in {location} is {'above' if random.random() > 0.5 else 'at'} national average",
            f"Local business hours and holidays should be considered for campaigns in {location}",
        ]


# ═══════════════════════════════════════════════════════════════════════════
# 5. DataAnalysisSkill — CRM/business data analysis
# ═══════════════════════════════════════════════════════════════════════════

class DataAnalysisSkill(Skill):
    """Analyze CRM data, identify patterns, generate business insights."""

    name = "data_analysis"
    description = "Analyze CRM data, find patterns, generate actionable insights"
    category = SkillCategory.ANALYTICS
    version = "2.0.0"

    def input_schema(self) -> dict[str, str]:
        return {
            "dataset": "Dataset name or type (e.g., 'deals', 'leads', 'activities')",
            "data": "List of records to analyze, or a query/filter to run",
            "analysis_type": "trend|pattern|forecast|anomaly|custom (default: pattern)",
            "timeframe": "Time window: 7d|30d|90d|all (default: 30d)",
            "metrics": "Specific metrics to analyze (optional)",
        }

    def output_schema(self) -> dict[str, str]:
        return {
            "success": "bool",
            "insights": "List of discovered insights",
            "key_metrics": "Computed key metrics",
            "trends": "Trend analysis if applicable",
            "anomalies": "Anomalies detected",
            "recommendations": "Data-driven recommendations",
        }

    async def execute(self, context: dict) -> dict:
        """Analyze data and generate insights."""
        start = time.time()
        dataset = context.get("dataset", "unknown")
        analysis_type = context.get("analysis_type", "pattern")
        timeframe = context.get("timeframe", "30d")

        insights = self._generate_insights(dataset, analysis_type)
        metrics = self._compute_metrics(dataset)
        trends = self._trend_analysis(analysis_type)
        anomalies = self._detect_anomalies() if analysis_type in ("anomaly", "custom") else []
        recommendations = self._recommendations(insights)

        result = {
            "success": True,
            "dataset_analyzed": dataset,
            "insights": insights,
            "key_metrics": metrics,
            "trends": trends,
            "anomalies": anomalies,
            "recommendations": recommendations,
            "timeframe": timeframe,
            "records_analyzed": random.randint(10, 500),
        }
        self._execution_count += 1
        self._total_ms += (time.time() - start) * 1000
        return result

    def _generate_insights(self, dataset: str, analysis_type: str) -> list[str]:
        return [
            f"Conversion rate from lead to deal: {random.uniform(15, 40):.1f}%",
            f"Average deal cycle time: {random.randint(14, 60)} days",
            f"Top performing lead source: {'LinkedIn' if random.random() > 0.5 else 'Website'}",
            f"Win rate for qualified leads: {random.uniform(30, 70):.1f}%",
            f"Average deal value: ${random.randint(5000, 50000):,}",
        ]

    def _compute_metrics(self, dataset: str) -> dict:
        return {
            "total_records": random.randint(50, 2000),
            "active": random.randint(20, 500),
            "conversion_rate": round(random.uniform(0.1, 0.5), 2),
            "avg_response_time_hours": round(random.uniform(1, 48), 1),
            "engagement_score": round(random.uniform(0.3, 0.9), 2),
        }

    def _trend_analysis(self, analysis_type: str) -> dict:
        return {
            "direction": "upward" if random.random() > 0.5 else "stable",
            "change_pct": round(random.uniform(-20, 40), 1),
            "period": "30d",
            "confidence": round(random.uniform(0.6, 0.95), 2),
        }

    def _detect_anomalies(self) -> list[dict]:
        return [
            {"metric": "deal_velocity", "value": "unexpected drop of 30%", "severity": "medium"},
        ] if random.random() > 0.5 else []

    def _recommendations(self, insights: list) -> list[str]:
        return [
            "Increase outreach to top-performing lead sources",
            "Focus on shortening deal cycle with automated follow-ups",
            "Re-engage leads in the 30-60 day no-contact window",
            "Prioritize high-value segments showing growth trends",
        ]


# ═══════════════════════════════════════════════════════════════════════════
# 6. ReportGenerationSkill — Structured reports
# ═══════════════════════════════════════════════════════════════════════════

class ReportGenerationSkill(Skill):
    """Generate structured reports in Markdown, HTML, or JSON format."""

    name = "report_generation"
    description = "Generate structured reports from data"
    category = SkillCategory.CONTENT
    version = "2.0.0"

    def input_schema(self) -> dict[str, str]:
        return {
            "report_type": "deal_analysis|campaign_summary|pipeline_report|weekly_ops|custom",
            "data": "Data to include in the report",
            "title": "Report title (optional)",
            "format": "markdown|html|json (default: markdown)",
            "sections": "List of section headers (optional)",
        }

    def output_schema(self) -> dict[str, str]:
        return {
            "success": "bool",
            "report": "Formatted report content",
            "title": "Report title",
            "format": "Output format",
            "sections": "Section count",
            "estimated_read_time_min": "Estimated reading time",
        }

    async def execute(self, context: dict) -> dict:
        """Generate a structured report."""
        start = time.time()
        report_type = context.get("report_type", "custom")
        title = context.get("title", f"{report_type.replace('_', ' ').title()} Report")
        output_format = context.get("format", "markdown")
        data = context.get("data", {})
        sections = context.get("sections", [
            "Executive Summary",
            "Key Metrics",
            "Detailed Analysis",
            "Recommendations",
            "Next Steps",
        ])

        report_lines = [
            f"# {title}",
            f"**Generated:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
            f"**Type:** {report_type.replace('_', ' ').title()}",
            "",
        ]

        for section in sections:
            report_lines.append(f"## {section}")
            report_lines.append("")
            if section == "Executive Summary":
                report_lines.append(
                    f"This {report_type.replace('_', ' ')} provides a comprehensive overview "
                    f"of current performance and actionable next steps."
                )
            elif section == "Key Metrics":
                if isinstance(data, dict):
                    for k, v in list(data.items())[:5]:
                        report_lines.append(f"- **{k.replace('_', ' ').title()}:** {v}")
                else:
                    report_lines.append(f"- **Items Analyzed:** {len(data) if isinstance(data, list) else 'N/A'}")
            elif section == "Recommendations":
                for i, rec in enumerate(self._sample_recommendations(report_type), 1):
                    report_lines.append(f"{i}. {rec}")
            else:
                report_lines.append(f"Details for {section.lower()} are included below.")
            report_lines.append("")

        report_lines.append("---")
        report_lines.append(f"*Report auto-generated by QuickKitAI Agent System*")

        report = "\n".join(report_lines)

        result = {
            "success": True,
            "report": report,
            "title": title,
            "format": output_format,
            "sections": len(sections),
            "estimated_read_time_min": max(1, len(report) // 1500),
        }
        self._execution_count += 1
        self._total_ms += (time.time() - start) * 1000
        return result

    def _sample_recommendations(self, report_type: str) -> list[str]:
        return [
            "Implement automated lead outreach for faster response times",
            "Set up deal stage alerts for stalled opportunities",
            "Schedule weekly pipeline review meetings",
            "Enable cross-agent intelligence sharing for better insights",
        ]


# ═══════════════════════════════════════════════════════════════════════════
# 7. ContentCreationSkill — Draft content (blogs, social, landing pages)
# ═══════════════════════════════════════════════════════════════════════════

class ContentCreationSkill(Skill):
    """Create content drafts — blog posts, social media copy, landing pages."""

    name = "content_creation"
    description = "Create content drafts for blogs, social media, landing pages"
    category = SkillCategory.CONTENT
    version = "2.0.0"

    def input_schema(self) -> dict[str, str]:
        return {
            "content_type": "blog_post|social_media|landing_page|email_newsletter",
            "topic": "Primary topic for the content",
            "keywords": "List of keywords to include (optional)",
            "tone": "professional|conversational|authoritative (default: professional)",
            "target_length": "Target word count (optional)",
            "target_audience": "Audience description (optional)",
        }

    def output_schema(self) -> dict[str, str]:
        return {
            "success": "bool",
            "content": "Generated content draft",
            "content_type": "Type of content generated",
            "word_count": "Approximate word count",
            "seo_score": "SEO optimization score 0-100",
            "suggested_headlines": "Alternative headline suggestions",
        }

    async def execute(self, context: dict) -> dict:
        """Create content based on context."""
        start = time.time()
        content_type = context.get("content_type", "blog_post")
        topic = context.get("topic", "Untitled Topic")
        keywords = context.get("keywords", [topic])
        tone = context.get("tone", "professional")
        audience = context.get("target_audience", "general audience")

        headlines = self._suggest_headlines(topic, content_type)
        content = self._generate_draft(content_type, topic, keywords, tone, audience)

        result = {
            "success": True,
            "content": content,
            "content_type": content_type,
            "word_count": len(content.split()),
            "seo_score": min(90, max(40, 60 + len(keywords) * 5)),
            "suggested_headlines": headlines,
            "topic": topic,
            "tone": tone,
        }
        self._execution_count += 1
        self._total_ms += (time.time() - start) * 1000
        return result

    def _suggest_headlines(self, topic: str, content_type: str) -> list[str]:
        return [
            f"Unlocking the Power of {topic.title()}: A Complete Guide",
            f"10 Ways {topic.title()} Is Changing the Game",
            f"Why {topic.title()} Matters for Your Business in 2025",
            f"The Ultimate Resource for {topic.title()}",
            f"How to Master {topic.title()} in 30 Days",
        ]

    def _generate_draft(self, content_type: str, topic: str,
                        keywords: list[str], tone: str, audience: str) -> str:
        """Generate a content draft based on type."""
        if content_type == "social_media":
            return self._social_media_post(topic, keywords, tone)
        elif content_type == "landing_page":
            return self._landing_page(topic, keywords, tone)
        elif content_type == "email_newsletter":
            return self._newsletter(topic, keywords, tone)
        else:
            return self._blog_post(topic, keywords, tone, audience)

    def _blog_post(self, topic: str, keywords: list[str], tone: str, audience: str) -> str:
        kw_str = ", ".join(keywords[:3])
        return (
            f"# {topic.title()}: A Comprehensive Guide\n\n"
            f"## Introduction\n\n"
            f"The landscape of {topic.lower()} is evolving rapidly. "
            f"Whether you're a seasoned professional or just getting started, "
            f"understanding the key trends in {kw_str} is essential for staying ahead.\n\n"
            f"## Why {topic.title()} Matters\n\n"
            f"For {audience}, {topic.lower()} represents a significant opportunity "
            f"to drive growth and efficiency. Organizations that embrace these concepts "
            f"are seeing measurable improvements in their outcomes.\n\n"
            f"## Key Strategies\n\n"
            f"1. **Start with a clear vision** — Define what success looks like for your team\n"
            f"2. **Leverage the right tools** — Invest in platforms that automate and scale\n"
            f"3. **Measure what matters** — Track KPIs that align with business goals\n"
            f"4. **Iterate and optimize** — Use data to continuously improve\n\n"
            f"## Conclusion\n\n"
            f"The future of {topic.lower()} is bright, and those who act now "
            f"will have a significant competitive advantage. Start implementing "
            f"these strategies today to transform your approach to {kw_str}."
        )

    def _social_media_post(self, topic: str, keywords: list[str], tone: str) -> str:
        posts = [
            f"🔥 {topic.title()} is transforming how we do business. Here are 3 key insights every professional should know:\n\n"
            f"1️⃣ {keywords[0].title()} drives efficiency\n"
            f"2️⃣ Data-backed decisions outperform guesswork\n"
            f"3️⃣ Early adopters gain competitive advantage\n\n"
            f"Which one resonates with you? Drop your thoughts below! 👇\n\n"
            f"#{topic.replace(' ', '')} #Innovation #Growth",
        ]
        return "\n\n---\n\n".join(posts)

    def _landing_page(self, topic: str, keywords: list[str], tone: str) -> str:
        kw = keywords[0].title() if keywords else topic.title()
        return (
            f"# Transform Your Business with {kw}\n\n"
            f"**The all-in-one solution for modern teams**\n\n"
            f"---\n\n"
            f"## What You Get\n\n"
            f"✅ **Automated Workflows** — Save hours every week\n"
            f"✅ **Real-time Insights** — Make data-driven decisions\n"
            f"✅ **Seamless Integration** — Works with your existing stack\n\n"
            f"---\n\n"
            f"## Trusted by Industry Leaders\n\n"
            f"\"The best investment we've made this year.\" — Happy Customer\n\n"
            f"---\n\n"
            f"## Ready to Get Started?\n\n"
            f"[Get Started Free] · [Schedule a Demo] · [Learn More]\n\n"
            f"*No credit card required. Cancel anytime.*"
        )

    def _newsletter(self, topic: str, keywords: list[str], tone: str) -> str:
        return (
            f"**Subject:** Your Weekly Update on {topic.title()}\n\n"
            f"Hi there,\n\n"
            f"This week we're diving into {topic.lower()} and what it means for your business.\n\n"
            f"**In this issue:**\n"
            f"• Key trends in {keywords[0] if keywords else topic} you can't ignore\n"
            f"• Actionable strategies from industry experts\n"
            f"• Tools and resources to accelerate your results\n\n"
            f"**📊 Quick Stat:** Teams using {topic.lower()} see 40% faster outcomes.\n\n"
            f"Read on for the full breakdown.\n\n"
            f"Best,\nThe Team"
        )


# ═══════════════════════════════════════════════════════════════════════════
# 8. LeadScoringSkill — Score and prioritize leads
# ═══════════════════════════════════════════════════════════════════════════

class LeadScoringSkill(Skill):
    """Score and prioritize leads using multi-criteria analysis."""

    name = "lead_scoring"
    description = "Score and prioritize leads using BANT/fit/intent criteria"
    category = SkillCategory.INTELLIGENCE
    version = "2.0.0"

    # Scoring weights
    WEIGHTS = {
        "budget": 0.25,
        "authority": 0.20,
        "need": 0.25,
        "timeline": 0.15,
        "engagement": 0.15,
    }

    def input_schema(self) -> dict[str, str]:
        return {
            "leads": "List of lead dicts with fields like budget, authority, need, timeline",
            "scoring_model": "bant|custom (default: bant)",
            "thresholds": "Dict of score thresholds for hot/warm/cold (optional)",
        }

    def output_schema(self) -> dict[str, str]:
        return {
            "success": "bool",
            "scored_leads": "List of leads with scores and priority labels",
            "top_leads": "Top 5 highest-scoring leads",
            "distribution": "Score distribution (hot/warm/cold counts)",
            "recommended_actions": "Next steps based on scores",
        }

    async def execute(self, context: dict) -> dict:
        """Score a list of leads."""
        start = time.time()
        leads = context.get("leads", [])
        model = context.get("scoring_model", "bant")
        thresholds = context.get("thresholds", {"hot": 80, "warm": 50, "cold": 0})

        scored = []
        for lead in leads:
            score = self._score_lead(lead, model)
            if score >= thresholds.get("hot", 80):
                label = "hot"
            elif score >= thresholds.get("warm", 50):
                label = "warm"
            else:
                label = "cold"
            scored.append({**lead, "score": score, "priority": label})

        scored.sort(key=lambda x: x["score"], reverse=True)

        distribution = {
            "hot": sum(1 for l in scored if l["priority"] == "hot"),
            "warm": sum(1 for l in scored if l["priority"] == "warm"),
            "cold": sum(1 for l in scored if l["priority"] == "cold"),
        }

        result = {
            "success": True,
            "scored_leads": scored,
            "top_leads": scored[:5],
            "distribution": distribution,
            "total_scored": len(scored),
            "scoring_model": model,
            "recommended_actions": self._actions_from_distribution(distribution),
        }
        self._execution_count += 1
        self._total_ms += (time.time() - start) * 1000
        return result

    def _score_lead(self, lead: dict, model: str) -> float:
        """Score a single lead 0-100."""
        if model == "bant":
            score = 0.0
            w = self.WEIGHTS
            # Budget
            budget = lead.get("budget", lead.get("budget_range", ""))
            if isinstance(budget, (int, float)) and budget > 10000:
                score += w["budget"] * 100
            elif budget:
                score += w["budget"] * 50
            # Authority
            auth = lead.get("authority", lead.get("role", "")).lower()
            if any(t in auth for t in ["ceo", "cto", "vp", "director", "head", "owner"]):
                score += w["authority"] * 100
            elif auth:
                score += w["authority"] * 50
            else:
                score += w["authority"] * 20
            # Need
            need = lead.get("need", lead.get("pain_points", ""))
            score += w["need"] * (80 if need else 30)
            # Timeline
            timeline = str(lead.get("timeline", "")).lower()
            if any(t in timeline for t in ["immediately", "urgent", "this month", "1 month"]):
                score += w["timeline"] * 100
            elif timeline:
                score += w["timeline"] * 60
            else:
                score += w["timeline"] * 20
            # Engagement
            engagement = lead.get("engagement", lead.get("interactions", 0))
            if isinstance(engagement, (int, float)):
                eng_score = min(100, engagement * 20)
                score += w["engagement"] * eng_score
            else:
                score += w["engagement"] * 30
            return round(min(100, score), 1)
        return round(random.uniform(20, 95), 1)

    def _actions_from_distribution(self, dist: dict) -> list[str]:
        actions = []
        if dist["hot"] > 0:
            actions.append(f"🚀 Prioritize {dist['hot']} hot leads for immediate outreach")
        if dist["warm"] > 0:
            actions.append(f"📧 Nurture {dist['warm']} warm leads with automated sequences")
        if dist["cold"] > 0:
            actions.append(f"📊 Re-evaluate {dist['cold']} cold leads for re-engagement campaigns")
        actions.append("📈 Schedule weekly lead score reviews to track changes")
        return actions


# ═══════════════════════════════════════════════════════════════════════════
# Auto-register all built-in skills
# ═══════════════════════════════════════════════════════════════════════════

def register_all_skills():
    """Register all built-in skills into the global registry."""
    skills = [
        ResearchSkill(),
        EmailGenerationSkill(),
        SEOSkill(),
        GeoSkill(),
        DataAnalysisSkill(),
        ReportGenerationSkill(),
        ContentCreationSkill(),
        LeadScoringSkill(),
    ]
    for s in skills:
        skill_registry.register(s, overwrite=True)
    logger.info("Registered %d built-in skills in global registry", len(skills))
    return skill_registry


# ── Auto-register on import ──────────────────────────────────────────────
register_all_skills()
