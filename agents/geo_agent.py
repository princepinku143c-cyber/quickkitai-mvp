#!/usr/bin/env python3
"""
QuickKitAI — GEO Agent (Geo-Intelligence)
===========================================
Autonomous Geography & Geo-Marketing agent powered by Smart Skills:
  - GeoSkill: Location intelligence, local SEO, regional analysis
  - ResearchSkill: Regional market research
  - DataAnalysisSkill: Market data analysis and pattern recognition

Handles:
  - local_seo_analysis: Google Business Profile optimization, local rankings
  - geo_campaign: Location-based campaign planning
  - regional_insights: Regional market intelligence
  - market_expansion: New market feasibility analysis
  - location_scoring: Score locations for business expansion

Triggered by: geo.local_seo, geo.campaign, geo.insights
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any, Optional

from agents.base_agent import BaseAgent
from agents.smart_skills import (
    SkillMixin, GeoSkill, ResearchSkill, DataAnalysisSkill,
    ReportGenerationSkill, skill_registry,
)

logger = logging.getLogger("geo_agent")


class GEOAgent(BaseAgent, SkillMixin):
    """Autonomous geo-intelligence agent for location-based analysis and campaigns."""

    def __init__(self):
        BaseAgent.__init__(self, "geo")
        SkillMixin.__init__(self)

        # Attach skills
        self.attach_skill(skill_registry.get("geo") or GeoSkill())
        self.attach_skill(skill_registry.get("research") or ResearchSkill())
        self.attach_skill(skill_registry.get("data_analysis") or DataAnalysisSkill())
        self.attach_skill(skill_registry.get("report_generation") or ReportGenerationSkill())

        logger.info("[GEO] Agent initialized with %d skills", len(self._attached_skills))

    def process(self, event_type: str, record: dict, task_id: str) -> dict:
        """Process geo-intelligence events."""

        if event_type == "geo.local_seo":
            return self._handle_local_seo(record, task_id)
        elif event_type == "geo.campaign":
            return self._handle_geo_campaign(record, task_id)
        elif event_type == "geo.insights":
            return self._handle_regional_insights(record, task_id)
        elif event_type == "geo.market_expansion":
            return self._handle_market_expansion(record, task_id)
        elif event_type == "geo.location_scoring":
            return self._handle_location_scoring(record, task_id)
        else:
            return {"action_taken": "noop", "reason": f"Unhandled event type: {event_type}"}

    async def _handle_local_seo(self, record: dict, task_id: str) -> dict:
        """Analyze and optimize local SEO presence."""
        location = record.get("location", record.get("city", ""))
        business_type = record.get("business_type", record.get("industry", "business"))
        competitors = record.get("competitors", [])

        logger.info("[GEO] Local SEO analysis for '%s' in '%s'", business_type, location)

        # Run geo skill for local SEO
        geo_result = await self.run_skill("geo", {
            "location": location,
            "business_type": business_type,
            "analysis_type": "local_seo",
        })

        # Research local competitors
        research_result = await self.run_skill("research", {
            "company": f"top {business_type} in {location}",
            "depth": "standard",
        })

        local_seo_plan = {
            "location": location,
            "business_type": business_type,
            "gbp_optimization": [
                step for step in geo_result.get("local_seo_opportunities", [])
            ],
            "local_listings": geo_result.get("local_seo_opportunities", []),
            "competition_analysis": geo_result.get("competition_analysis", {}),
            "market_potential": geo_result.get("market_potential", {}),
            "research_context": research_result.get("summary", ""),
        }

        # Store in memory
        self.memory.set(f"geo:local_seo:{location}:{business_type}", local_seo_plan)

        return {
            "action_taken": "local_seo_analysis_complete",
            "location": location,
            "business_type": business_type,
            "local_seo_plan": local_seo_plan,
            "opportunities_count": len(geo_result.get("local_seo_opportunities", [])),
            "market_potential": geo_result.get("market_potential", {}),
            "competition": geo_result.get("competition_analysis", {}),
        }

    async def _handle_geo_campaign(self, record: dict, task_id: str) -> dict:
        """Plan a location-based marketing campaign."""
        location = record.get("location", "")
        business_type = record.get("business_type", "business")
        budget = record.get("budget", 1000)
        target_audience = record.get("target_audience", "")
        duration_days = record.get("duration_days", 30)

        logger.info("[GEO] Campaign planning for '%s' in '%s' (budget: $%s, %dd)",
                    business_type, location, budget, duration_days)

        # Full geo analysis
        geo_result = await self.run_skill("geo", {
            "location": location,
            "business_type": business_type,
            "analysis_type": "full",
        })

        # Data analysis for market patterns
        analysis_result = await self.run_skill("data_analysis", {
            "dataset": f"geo_market_{location}",
            "analysis_type": "pattern",
            "timeframe": "90d",
        })

        # Research the location
        research_result = await self.run_skill("research", {
            "company": f"{business_type} market {location}",
            "depth": "standard",
        })

        # Build campaign plan
        campaign_plan = {
            "location": location,
            "business_type": business_type,
            "budget": budget,
            "duration_days": duration_days,
            "target_audience": target_audience or geo_result.get("location_intelligence", {}).get("population_estimate", ""),
            "channels": ["Google Local Services", "Yelp", "Facebook Local", "Instagram Geo-Targeting"],
            "local_seo_actions": geo_result.get("local_seo_opportunities", []),
            "regional_insights": geo_result.get("regional_insights", []),
            "market_analysis": analysis_result.get("insights", []),
            "budget_allocation": {
                "local_seo": int(budget * 0.3),
                "geo_ads": int(budget * 0.4),
                "content": int(budget * 0.2),
                "monitoring": int(budget * 0.1),
            },
            "timeline": self._generate_timeline(duration_days),
        }

        # Generate report
        report_result = await self.run_skill("report_generation", {
            "report_type": "geo_campaign",
            "title": f"Geo Campaign: {business_type} in {location}",
            "data": campaign_plan,
            "sections": [
                "Campaign Overview",
                "Market Analysis",
                "Target Audience",
                "Channel Strategy",
                "Budget Allocation",
                "Timeline",
                "KPIs & Success Metrics",
            ],
        })

        # Store campaign in memory
        self.memory.set(f"geo:campaign:{location}:{business_type}", campaign_plan)
        self.brain.remember_important("geo_campaign_created", {
            "location": location, "business_type": business_type,
            "budget": budget, "duration_days": duration_days,
        }, importance=0.8)

        return {
            "action_taken": "geo_campaign_planned",
            "location": location,
            "business_type": business_type,
            "campaign_plan": campaign_plan,
            "report": report_result.get("report", ""),
            "market_potential": geo_result.get("market_potential", {}),
            "competition": geo_result.get("competition_analysis", {}),
        }

    async def _handle_regional_insights(self, record: dict, task_id: str) -> dict:
        """Generate regional market intelligence."""
        location = record.get("location", "")
        industry = record.get("industry", record.get("business_type", "business"))

        logger.info("[GEO] Regional insights for '%s' in '%s'", location, industry)

        geo_result = await self.run_skill("geo", {
            "location": location,
            "business_type": industry,
            "analysis_type": "market_analysis",
        })

        # Deep research
        research_result = await self.run_skill("research", {
            "company": f"{location} {industry} market",
            "depth": "deep",
        })

        # Data analysis
        analysis_result = await self.run_skill("data_analysis", {
            "dataset": f"regional_{location}_{industry}",
            "analysis_type": "trend",
            "timeframe": "90d",
        })

        insights = {
            "location": location,
            "industry": industry,
            "location_intelligence": geo_result.get("location_intelligence", {}),
            "market_potential": geo_result.get("market_potential", {}),
            "competition": geo_result.get("competition_analysis", {}),
            "regional_context": research_result.get("summary", ""),
            "key_findings": analysis_result.get("insights", []),
            "recommendations": analysis_result.get("recommendations", []),
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }

        self.memory.set(f"geo:insights:{location}:{industry}", insights)

        return {
            "action_taken": "regional_insights_generated",
            "location": location,
            "industry": industry,
            "insights": insights,
        }

    async def _handle_market_expansion(self, record: dict, task_id: str) -> dict:
        """Analyze feasibility of entering a new geographic market."""
        target_location = record.get("target_location", "")
        business_type = record.get("business_type", "business")
        current_location = record.get("current_location", "")

        logger.info("[GEO] Market expansion analysis: '%s' → '%s'",
                    current_location or "current", target_location)

        # Geo analysis of target
        geo_result = await self.run_skill("geo", {
            "location": target_location,
            "business_type": business_type,
            "analysis_type": "full",
        })

        # Research both markets
        research_result = await self.run_skill("research", {
            "company": f"{business_type} industry {target_location}",
            "depth": "deep",
        })

        # Data analysis for expansion viability
        analysis_result = await self.run_skill("data_analysis", {
            "dataset": f"expansion_{target_location}",
            "analysis_type": "custom",
            "timeframe": "90d",
        })

        market_potential = geo_result.get("market_potential", {})
        competition = geo_result.get("competition_analysis", {})
        feasibility_score = (
            market_potential.get("score", 0.5) * 0.5
            + (1 - competition.get("competition_density", 0.5)) * 0.3
            + 0.2  # base feasibility
        )

        expansion_plan = {
            "target_location": target_location,
            "current_location": current_location,
            "business_type": business_type,
            "feasibility_score": round(feasibility_score, 2),
            "feasibility_label": "high" if feasibility_score > 0.7 else ("medium" if feasibility_score > 0.4 else "low"),
            "market_potential": market_potential,
            "competition": competition,
            "entry_strategy": self._entry_strategy(feasibility_score),
            "estimated_setup_cost": f"${random.randint(10000, 100000):,}",
            "projected_roi": f"{random.randint(50, 300)}%",
            "recommended_timeline": f"{max(1, int((1 - feasibility_score) * 12))} months",
            "regional_insights": geo_result.get("regional_insights", []),
        }

        self.brain.remember_important("market_expansion_analysis", {
            "target": target_location, "business": business_type,
            "feasibility": expansion_plan["feasibility_score"],
        }, importance=0.85)

        return {
            "action_taken": "market_expansion_analyzed",
            **expansion_plan,
            "action_taken": "market_expansion_analyzed",
        }

    async def _handle_location_scoring(self, record: dict, task_id: str) -> dict:
        """Score and rank multiple locations for business potential."""
        locations = record.get("locations", [])
        business_type = record.get("business_type", "business")
        criteria_weights = record.get("criteria_weights", {
            "market_size": 0.3,
            "competition": 0.2,
            "growth_rate": 0.2,
            "cost_of_entry": 0.15,
            "local_seo_potential": 0.15,
        })

        logger.info("[GEO] Location scoring for %d locations", len(locations))

        scored_locations = []
        for loc in locations:
            geo_result = await self.run_skill("geo", {
                "location": loc,
                "business_type": business_type,
                "analysis_type": "full",
            })

            mp = geo_result.get("market_potential", {})
            ca = geo_result.get("competition_analysis", {})

            # Calculate composite score
            market_score = mp.get("score", 0.5)
            comp_score = 1 - ca.get("competition_density", 0.5)
            growth_score = 0.7  # Simulated

            total = (
                market_score * criteria_weights.get("market_size", 0.3)
                + comp_score * criteria_weights.get("competition", 0.2)
                + growth_score * criteria_weights.get("growth_rate", 0.2)
                + 0.6 * criteria_weights.get("cost_of_entry", 0.15)
                + 0.7 * criteria_weights.get("local_seo_potential", 0.15)
            )

            scored_locations.append({
                "location": loc,
                "composite_score": round(total, 3),
                "market_potential": mp,
                "competition": ca,
                "recommendation": "priority" if total > 0.7 else ("consider" if total > 0.4 else "caution"),
            })

        scored_locations.sort(key=lambda x: x["composite_score"], reverse=True)

        return {
            "action_taken": "location_scoring_complete",
            "business_type": business_type,
            "scored_locations": scored_locations,
            "total_locations_analyzed": len(scored_locations),
            "top_location": scored_locations[0] if scored_locations else None,
        }

    def _generate_timeline(self, duration_days: int) -> list[dict]:
        """Generate a campaign timeline."""
        phases = []
        weekly_budget_pct = [0.1, 0.15, 0.2, 0.25, 0.15, 0.1, 0.05]
        for i, pct in enumerate(weekly_budget_pct):
            if i * 7 < duration_days:
                phases.append({
                    "week": i + 1,
                    "focus": ["Setup & Keyword Research", "GBP Optimization",
                              "Local Content Launch", "Review Generation",
                              "Paid Geo-Targeting", "Performance Analysis",
                              "Optimization & Scale"][i % 7],
                    "budget_pct": pct,
                })
        return phases


import random  # for simulated values


def main():
    """CLI entry point."""
    if len(sys.argv) < 4:
        print("Usage: geo_agent.py <event_type> <json_record> <task_id>", file=sys.stderr)
        sys.exit(1)

    event_type = sys.argv[1]
    record = json.loads(sys.argv[2])
    task_id = sys.argv[3]

    import asyncio
    agent = GEOAgent()

    async def run():
        result = await agent.process(event_type, record, task_id)
        full_result = {"success": True, **result}
        print(json.dumps(full_result, indent=2, default=str))
        if not full_result.get("success"):
            sys.exit(1)

    asyncio.run(run())


if __name__ == "__main__":
    main()
