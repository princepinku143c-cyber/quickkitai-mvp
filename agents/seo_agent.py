#!/usr/bin/env python3
"""
QuickKitAI — SEO Agent
=======================
Autonomous SEO agent powered by Smart Skills:
  - SEOSkill: Keyword research, on-page analysis, competitor gaps
  - ResearchSkill: Company/industry research for content targeting
  - ContentCreationSkill: Draft SEO-optimized content

Handles:
  - keyword_analysis: Deep keyword research with difficulty/volume/CPC
  - content_optimization: On-page suggestions for existing content
  - rank_tracking: Monitor and report ranking changes
  - competitor_analysis: Identify competitor gaps and opportunities
  - seo_audit: Full SEO health audit for a domain

Triggered by: seo.keyword_analysis, seo.content_optimization, seo.rank_tracking
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any, Optional

from agents.base_agent import BaseAgent
from agents.smart_skills import (
    SkillMixin, SEOSkill, ResearchSkill, ContentCreationSkill,
    ReportGenerationSkill, skill_registry,
)

logger = logging.getLogger("seo_agent")


class SEOAgent(BaseAgent, SkillMixin):
    """Autonomous SEO agent for keyword research, content optimization, and rank tracking."""

    def __init__(self):
        BaseAgent.__init__(self, "seo")
        SkillMixin.__init__(self)

        # Attach skills
        self.attach_skill(skill_registry.get("seo") or SEOSkill())
        self.attach_skill(skill_registry.get("research") or ResearchSkill())
        self.attach_skill(skill_registry.get("content_creation") or ContentCreationSkill())
        self.attach_skill(skill_registry.get("report_generation") or ReportGenerationSkill())

        logger.info("[SEO] Agent initialized with %d skills", len(self._attached_skills))

    def process(self, event_type: str, record: dict, task_id: str) -> dict:
        """Process SEO-related events."""

        if event_type == "seo.keyword_analysis":
            return self._handle_keyword_analysis(record, task_id)
        elif event_type == "seo.content_optimization":
            return self._handle_content_optimization(record, task_id)
        elif event_type == "seo.rank_tracking":
            return self._handle_rank_tracking(record, task_id)
        elif event_type == "seo.competitor_analysis":
            return self._handle_competitor_analysis(record, task_id)
        elif event_type == "seo.audit":
            return self._handle_full_audit(record, task_id)
        else:
            return {"action_taken": "noop", "reason": f"Unhandled event type: {event_type}"}

    async def _handle_keyword_analysis(self, record: dict, task_id: str) -> dict:
        """Perform deep keyword research and analysis."""
        keyword = record.get("keyword", record.get("query", ""))
        industry = record.get("industry", "general")
        competitors = record.get("competitors", [])

        logger.info("[SEO] Keyword analysis: '%s' in '%s'", keyword, industry)

        # Run SEO skill
        seo_result = await self.run_skill("seo", {
            "keyword": keyword,
            "industry": industry,
            "competitors": competitors,
            "analysis_type": "full",
        })

        # Store keyword research in memory
        self.memory.set(f"seo:keyword:{keyword}", {
            "keyword": keyword,
            "industry": industry,
            "difficulty": seo_result.get("keyword_analysis", {}).get("difficulty"),
            "volume": seo_result.get("keyword_analysis", {}).get("volume"),
            "analyzed_at": datetime.now(timezone.utc).isoformat(),
        })

        # Log in episodic memory
        self.brain.learn_fact(f"seo:keyword_analysis:{keyword}", seo_result,
                              "seo_insights", importance=0.6)

        return {
            "action_taken": "keyword_analysis_complete",
            "keyword": keyword,
            "industry": industry,
            "keyword_analysis": seo_result.get("keyword_analysis", {}),
            "on_page_suggestions": seo_result.get("on_page_suggestions", []),
            "competitor_insights": seo_result.get("competitor_insights", {}),
            "content_recommendations": seo_result.get("content_recommendations", []),
            "overall_score": seo_result.get("overall_score", 0),
            "skill_stats": self.get_skill("seo").stats() if self.has_skill("seo") else {},
        }

    async def _handle_content_optimization(self, record: dict, task_id: str) -> dict:
        """Analyze and optimize existing content for SEO."""
        url = record.get("url", "")
        keyword = record.get("keyword", "")
        industry = record.get("industry", "general")

        logger.info("[SEO] Content optimization for '%s' targeting '%s'", url or "N/A", keyword)

        # Research the space
        research_result = await self.run_skill("research", {
            "company": industry,
            "depth": "quick",
        })

        # Get SEO recommendations
        seo_result = await self.run_skill("seo", {
            "keyword": keyword,
            "industry": industry,
            "analysis_type": "on_page",
        })

        # Get content creation suggestions
        content_result = await self.run_skill("content_creation", {
            "content_type": "blog_post",
            "topic": keyword,
            "keywords": [keyword, industry],
            "target_audience": industry,
        })

        optimization_plan = {
            "url": url,
            "target_keyword": keyword,
            "industry": industry,
            "suggestions": seo_result.get("on_page_suggestions", []),
            "content_headlines": content_result.get("suggested_headlines", []),
            "content_draft": content_result.get("content", ""),
            "research_context": research_result.get("summary", ""),
        }

        self.memory.set(f"seo:optimization:{keyword}", optimization_plan)

        return {
            "action_taken": "content_optimization_complete",
            "url": url,
            "keyword": keyword,
            "suggestions_count": len(seo_result.get("on_page_suggestions", [])),
            "optimization_plan": optimization_plan,
            "skill_stats": {
                "seo": self.get_skill("seo").stats() if self.has_skill("seo") else {},
                "content_creation": self.get_skill("content_creation").stats() if self.has_skill("content_creation") else {},
            },
        }

    async def _handle_rank_tracking(self, record: dict, task_id: str) -> dict:
        """Track and report keyword rankings."""
        keyword = record.get("keyword", "")
        domain = record.get("domain", "")
        location = record.get("location", "")

        logger.info("[SEO] Rank tracking: '%s' on '%s'", keyword, domain)

        # Simulate rank tracking — in production calls SERP API
        rank_data = {
            "keyword": keyword,
            "domain": domain or "unknown",
            "current_rank": random.randint(1, 50),
            "previous_rank": random.randint(1, 50),
            "search_volume": f"{random.randint(100, 10000):,}/month",
            "serp_features": ["featured_snippet", "people_also_ask"] if random.random() > 0.5 else [],
            "tracked_at": datetime.now(timezone.utc).isoformat(),
        }

        # Calculate change
        rank_change = (rank_data.get("previous_rank", 0) or 50) - (rank_data.get("current_rank", 0) or 50)
        rank_data["change"] = rank_change
        rank_data["direction"] = "up" if rank_change > 0 else ("down" if rank_change < 0 else "stable")

        # Store in memory for trend tracking
        rankings = self.memory.get(f"seo:rankings:{keyword}", [])
        rankings.append(rank_data)
        self.memory.set(f"seo:rankings:{keyword}", rankings[-30:])  # Keep last 30

        return {
            "action_taken": "rank_tracking_complete",
            "keyword": keyword,
            "domain": domain,
            "rank_data": rank_data,
            "trend": rank_data["direction"],
            "change": abs(rank_change),
        }

    async def _handle_competitor_analysis(self, record: dict, task_id: str) -> dict:
        """Analyze competitor SEO strategies and find gaps."""
        keyword = record.get("keyword", "")
        competitors = record.get("competitors", [])
        industry = record.get("industry", "general")

        logger.info("[SEO] Competitor analysis: '%s' vs %s", keyword, competitors)

        seo_result = await self.run_skill("seo", {
            "keyword": keyword,
            "industry": industry,
            "competitors": competitors,
            "analysis_type": "competitor_gap",
        })

        # Generate a mini-report
        report_result = await self.run_skill("report_generation", {
            "report_type": "competitor_seo_analysis",
            "title": f"SEO Competitive Analysis: {keyword}",
            "data": {
                "keyword": keyword,
                "competitors_analyzed": len(competitors),
                "gaps_found": len(seo_result.get("competitor_insights", {}).get("keyword_gaps", [])),
            },
        })

        return {
            "action_taken": "competitor_analysis_complete",
            "keyword": keyword,
            "competitors": competitors,
            "insights": seo_result.get("competitor_insights", {}),
            "content_gaps": seo_result.get("content_recommendations", []),
            "report": report_result.get("report", ""),
        }

    async def _handle_full_audit(self, record: dict, task_id: str) -> dict:
        """Run a full SEO health audit."""
        domain = record.get("domain", record.get("url", ""))
        industry = record.get("industry", "general")

        logger.info("[SEO] Full audit for '%s'", domain)

        # Run multiple skills in parallel-ish (sequentially for now)
        # Research the domain's industry space
        research = await self.run_skill("research", {"company": domain, "depth": "deep"})

        # Run comprehensive SEO analysis
        seo = await self.run_skill("seo", {
            "keyword": domain,
            "industry": industry,
            "analysis_type": "full",
        })

        # Generate content strategy
        content = await self.run_skill("content_creation", {
            "content_type": "blog_post",
            "topic": f"{industry} best practices 2025",
            "keywords": [industry, domain, "best practices"],
            "target_audience": industry,
        })

        # Generate audit report
        report = await self.run_skill("report_generation", {
            "report_type": "seo_audit",
            "title": f"SEO Audit Report: {domain}",
            "data": {
                "domain": domain,
                "overall_score": seo.get("overall_score", 0),
                "industry": industry,
            },
            "sections": [
                "Executive Summary",
                "Technical SEO",
                "On-Page Analysis",
                "Keyword Opportunities",
                "Content Strategy",
                "Competitor Landscape",
                "Recommendations",
            ],
        })

        audit_result = {
            "action_taken": "full_seo_audit_complete",
            "domain": domain,
            "industry": industry,
            "overall_score": seo.get("overall_score", 0),
            "keyword_analysis": seo.get("keyword_analysis", {}),
            "on_page_suggestions": seo.get("on_page_suggestions", []),
            "competitor_insights": seo.get("competitor_insights", {}),
            "content_recommendations": seo.get("content_recommendations", []),
            "research_summary": research.get("summary", ""),
            "content_strategy": {
                "headlines": content.get("suggested_headlines", []),
                "draft": content.get("content", ""),
            },
            "report": report.get("report", ""),
            "skill_stats": {
                name: s.stats() for name, s in self._attached_skills.items()
            },
        }

        # Store as important memory
        self.brain.remember_important("seo_audit", {
            "domain": domain,
            "score": seo.get("overall_score", 0),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }, importance=0.9)

        return audit_result


# Need random for simulated rank tracking
import random


def main():
    """CLI entry point."""
    if len(sys.argv) < 4:
        print("Usage: seo_agent.py <event_type> <json_record> <task_id>", file=sys.stderr)
        sys.exit(1)

    event_type = sys.argv[1]
    record = json.loads(sys.argv[2])
    task_id = sys.argv[3]

    import asyncio
    agent = SEOAgent()

    # Run the async process and get result
    async def run():
        if event_type in ("seo.keyword_analysis", "seo.content_optimization",
                          "seo.rank_tracking", "seo.competitor_analysis", "seo.audit"):
            result = await agent.process(event_type, record, task_id)
        else:
            result = agent.process(event_type, record, task_id)
        # Wrap in handle_event format
        full_result = {"success": True, **result}
        print(json.dumps(full_result, indent=2, default=str))
        if not full_result.get("success"):
            sys.exit(1)

    asyncio.run(run())


if __name__ == "__main__":
    main()
