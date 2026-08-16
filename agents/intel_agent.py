#!/usr/bin/env python3
"""
QuickKitAI — Intel Agent (Upgraded with Smart Skills)
======================================================
Autonomous intelligence agent that:
  1. Analyzes deal stage changes
  2. Uses DataAnalysisSkill for pattern detection
  3. Uses ResearchSkill for competitive context
  4. Compares deal amounts against historical averages
  5. Generates insights and recommendations
  6. Identifies risks (stalled deals, low-probability stages)

Skills: DataAnalysisSkill, ResearchSkill

Triggered by: deal.stage.updated
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any, Optional

from agents.base_agent import BaseAgent
from agents.smart_skills import (
    SkillMixin, DataAnalysisSkill, ResearchSkill,
    ReportGenerationSkill, skill_registry,
)

logger = logging.getLogger("intel_agent")

# Deal stage definitions
DEAL_STAGES = {
    "NEW": {"weight": 1, "probability": 0.1, "label": "New"},
    "SCREENING": {"weight": 2, "probability": 0.2, "label": "Screening"},
    "MEETING": {"weight": 3, "probability": 0.4, "label": "Meeting Scheduled"},
    "PROPOSAL": {"weight": 4, "probability": 0.6, "label": "Proposal"},
    "NEGOTIATION": {"weight": 5, "probability": 0.8, "label": "Negotiation"},
    "WON": {"weight": 6, "probability": 1.0, "label": "Won"},
    "LOST": {"weight": 0, "probability": 0.0, "label": "Lost"},
}

STAGE_FLOW = ["NEW", "SCREENING", "MEETING", "PROPOSAL", "NEGOTIATION", "WON"]


class IntelAgent(BaseAgent, SkillMixin):
    """Autonomous intelligence agent for deal analysis — upgraded with Smart Skills."""

    def __init__(self):
        BaseAgent.__init__(self, "intel")
        SkillMixin.__init__(self)

        # Attach skills
        self.attach_skill(skill_registry.get("data_analysis") or DataAnalysisSkill())
        self.attach_skill(skill_registry.get("research") or ResearchSkill())
        self.attach_skill(skill_registry.get("report_generation") or ReportGenerationSkill())

        logger.info("[Intel] Agent initialized with %d skills", len(self._attached_skills))

    def process(self, event_type: str, record: dict, task_id: str) -> dict:
        """Process intelligence-related events."""

        if event_type == "deal.stage.updated":
            return self._analyze_deal_stage(record, task_id)
        elif event_type == "opportunity.updated":
            return self._analyze_opportunity(record, task_id)
        else:
            return {"action_taken": "noop", "reason": f"Unhandled event type: {event_type}"}

    async def _run_data_analysis(self, dataset: str, analysis_type: str) -> dict:
        """Run data analysis using DataAnalysisSkill."""
        result = await self.run_skill("data_analysis", {
            "dataset": dataset,
            "analysis_type": analysis_type,
            "timeframe": "90d",
        })
        return result

    async def _analyze_deal_stage(self, record: dict, task_id: str) -> dict:
        """Analyze a deal stage change and generate insights with skill-powered analysis."""
        deal_id = record.get("id", "unknown")
        deal_name = record.get("name", "Unnamed Deal")
        amount = record.get("amount", 0)
        stage = record.get("stage", record.get("dealStage", "")).upper()
        previous_stage = record.get("previous_stage", record.get("previousStage", "")).upper()

        # Track in memory
        self.memory.set(f"intel:deal:{deal_id}", {
            "name": deal_name, "amount": amount, "stage": stage,
            "last_updated": datetime.now(timezone.utc).isoformat(),
        })

        # Advanced memory: store deal fact semantically
        self.brain.learn_fact(f"deal:{deal_id}:info", {
            "name": deal_name, "amount": amount, "stage": stage,
        }, "deals", importance=0.7)

        # Record stage change as episodic event
        self.brain.record_event("deal_stage_change", {
            "deal_id": deal_id, "deal_name": deal_name,
            "from": previous_stage or "N/A",
            "to": stage, "amount": amount,
        }, importance=0.6)

        # ── Run data analysis on deal patterns ──
        analysis_result = await self._run_data_analysis(
            f"deals_{deal_id}",
            "pattern" if stage != "LOST" else "anomaly",
        )

        # Run research on the deal's company/industry context
        research_result = await self.run_skill("research", {
            "company": deal_name,
            "depth": "quick",
        })

        # ── Stage progression analysis ──
        insights = list(analysis_result.get("insights", []))
        risks = []
        recommendations = list(analysis_result.get("recommendations", []))

        if previous_stage and stage:
            if previous_stage in STAGE_FLOW and stage in STAGE_FLOW:
                prev_idx = STAGE_FLOW.index(previous_stage)
                curr_idx = STAGE_FLOW.index(stage)
                if curr_idx > prev_idx:
                    insights.append(f"✅ Positive progression: {previous_stage} → {stage}")
                elif curr_idx < prev_idx:
                    risks.append(f"⚠️ Regression: Deal moved BACK from {previous_stage} to {stage}")
                elif curr_idx == prev_idx:
                    insights.append(f"ℹ️ Stage unchanged: still at {stage}")
            else:
                insights.append(f"Stage changed: {previous_stage} → {stage}" if previous_stage else f"Stage set: {stage}")

        # ── Amount-based analysis ──
        if amount:
            avg_amount = self.memory.get("intel:avg_deal_amount", 0)
            if avg_amount:
                ratio = amount / avg_amount
                if ratio > 2.0:
                    insights.append(f"💰 High-value deal: ₹{amount:,.0f} ({(ratio-1)*100:.0f}% above average)")
                elif ratio < 0.5:
                    insights.append(f"📉 Small deal: ₹{amount:,.0f} ({(1-ratio)*100:.0f}% below average)")
                else:
                    insights.append(f"📊 Average deal: ₹{amount:,.0f}")

            count = self.memory.get("intel:deal_count", 0)
            new_count = count + 1
            new_avg = ((avg_amount * count) + float(amount)) / new_count
            self.memory.set("intel:avg_deal_amount", new_avg)
            self.memory.set("intel:deal_count", new_count)

        # ── Stage probability & risk ──
        stage_info = DEAL_STAGES.get(stage, {})
        probability = stage_info.get("probability", 0.5)

        if probability <= 0.2:
            risks.append(f"🟢 Early stage ({stage_info.get('label')}) — low probability ({probability*100:.0f}%)")
            recommendations.append("Schedule discovery meeting to qualify lead")
        elif probability <= 0.4:
            insights.append(f"🔄 Mid pipeline ({stage_info.get('label')}) — {probability*100:.0f}% probability")
            recommendations.append("Prepare product demo and case studies")
        elif probability <= 0.6:
            insights.append(f"📋 Advanced ({stage_info.get('label')}) — {probability*100:.0f}% probability")
            recommendations.append("Customize proposal, address objections")
        elif probability >= 0.8:
            insights.append(f"🎯 Closing stage ({stage_info.get('label')}) — {probability*100:.0f}% probability")
            recommendations.append("Prepare contract, follow up urgently")

        if stage == "LOST":
            insights.append("❌ Deal lost — performing loss analysis")
            self.memory.set(f"intel:lost_deals:{deal_id}", {
                "name": deal_name, "amount": amount,
                "lost_at": datetime.now(timezone.utc).isoformat(),
            })
        elif stage == "WON":
            insights.append("🎉 Deal won! Great work!")
            recommendations.append("Hand off to onboarding team")

        # ── Time-based analysis ──
        created_at = record.get("createdAt", "")
        if created_at:
            try:
                created = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
                now = datetime.now(timezone.utc)
                days_in_pipeline = (now - created).days
                if days_in_pipeline > 30:
                    risks.append(f"⏱️ Deal has been in pipeline for {days_in_pipeline} days — consider follow-up")
            except Exception:
                pass

        # ── Stalled deal check ──
        last_interaction = self.memory.get(f"intel:deal:{deal_id}:last_interaction")
        if last_interaction:
            try:
                last = datetime.fromisoformat(last_interaction)
                days_since = (datetime.now(timezone.utc) - last).days
                if days_since > 7:
                    risks.append(f"⚠️ No activity for {days_since} days — deal may be stalling")
                    recommendations.append("Immediate follow-up call recommended")
            except Exception:
                pass

        # ── Generate report ──
        report_result = await self.run_skill("report_generation", {
            "report_type": "deal_analysis",
            "title": f"Deal Analysis: {deal_name}",
            "data": {
                "deal": deal_name,
                "stage": stage,
                "amount": amount,
                "insights": insights,
                "risks": risks,
            },
            "sections": [
                "Executive Summary",
                "Stage Analysis",
                "Risk Assessment",
                "Recommendations",
                "Next Steps",
            ],
        })

        analysis = {
            "action_taken": "deal_analysis_complete",
            "deal_id": deal_id,
            "deal_name": deal_name,
            "stage": stage,
            "previous_stage": previous_stage,
            "amount": amount,
            "probability": probability,
            "insights": insights,
            "risks": risks,
            "recommendations": recommendations,
            "insight_summary": " | ".join(insights + risks),
            "skill_insights": {
                "data_analysis": analysis_result.get("insights", []),
                "research_context": research_result.get("summary", ""),
            },
            "report": report_result.get("report", ""),
            "skills_used": list(self._attached_skills.keys()),
        }

        # Log to Twenty CRM
        if deal_id and deal_id != "unknown" and not deal_id.startswith("test-"):
            try:
                note = (
                    f"🤖 [Intel Agent Auto] Deal Analysis\n\n"
                    f"**Deal:** {deal_name}\n"
                    f"**Stage:** {stage} (was: {previous_stage or 'N/A'})\n"
                    f"**Amount:** ₹{amount:,.0f}\n\n"
                    f"**Insights:**\n" + "\n".join(f"- {i}" for i in insights) + "\n\n"
                    f"**Risks:**\n" + "\n".join(f"- {r}" for r in risks) + "\n\n"
                    f"**Recommendations:**\n" + "\n".join(f"- {r}" for r in recommendations)
                )
                self.retry(self.client.add_note, deal_id, note)
            except Exception as e:
                logger.warning("Could not add analysis note for deal %s: %s", deal_id, e)

        # Store last update
        self.memory.set(f"intel:deal:{deal_id}:last_interaction",
                        datetime.now(timezone.utc).isoformat())

        # Remember important deals
        if risks:
            self.brain.remember_important("deal_risk", {
                "deal_id": deal_id, "deal_name": deal_name,
                "risks": risks, "amount": amount,
            }, importance=0.8)

        return analysis

    async def _analyze_opportunity(self, record: dict, task_id: str) -> dict:
        """Analyze opportunity updates with data analysis skill."""
        result = await self._analyze_deal_stage(record, task_id)
        return result


def main():
    """CLI entry point: called by kanban dispatcher."""
    import asyncio

    if len(sys.argv) < 4:
        print("Usage: intel_agent.py <event_type> <json_record> <task_id>", file=sys.stderr)
        sys.exit(1)

    event_type = sys.argv[1]
    record = json.loads(sys.argv[2])
    task_id = sys.argv[3]

    agent = IntelAgent()

    async def run():
        result = await agent.handle_event(event_type, record, task_id)
        print(json.dumps(result, indent=2, default=str))
        if not result.get("success"):
            sys.exit(1)

    asyncio.run(run())


if __name__ == "__main__":
    main()
