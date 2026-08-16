#!/usr/bin/env python3
"""
QuickKitAI — Sales Agent (Upgraded with Smart Skills)
======================================================
Autonomous sales agent that:
  1. Fetches new lead details from Twenty CRM
  2. Uses ResearchSkill for lead/company intelligence
  3. Uses EmailGenerationSkill for personalized outreach
  4. Uses LeadScoringSkill to prioritize leads
  5. Logs outreach activity to Twenty CRM timeline
  6. Updates lead status to "contacted"
  7. Updates kanban board task status

Skills: ResearchSkill, EmailGenerationSkill, LeadScoringSkill

Triggered by: lead.created, deal.created
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any, Optional

from agents.base_agent import BaseAgent
from agents.approval_system import approval_system
from agents.smart_skills import (
    SkillMixin, ResearchSkill, EmailGenerationSkill,
    LeadScoringSkill, skill_registry,
)

logger = logging.getLogger("sales_agent")

# Email/outreach templates
OUTREACH_TEMPLATES = {
    "initial": """Hi {name},

Thanks for your interest in QuickKitAI! I noticed you recently connected with us.

I'd love to schedule a quick call to understand your requirements and show you how our AI-powered agent system can help your business automate lead management, deal tracking, and customer follow-ups.

Are you available for a 15-minute chat this week?

Best regards,
Sales Team
QuickKitAI""",

    "followup": """Hi {name},

Just following up on my previous message. I wanted to make sure you received the information about QuickKitAI's autonomous agent system.

Our platform can help you:
- 🤖 Automate lead outreach and follow-ups
- 📊 Track deals through the pipeline
- 🔄 Sync seamlessly with Twenty CRM
- ⏰ Never miss a follow-up again

Would you be open to a quick demo?

Best regards,
Sales Team
QuickKitAI""",

    "deal": """Hi {name},

Great news! We've created a new deal for {company} in our pipeline.

Here's what we'll be working on:
- Understanding your business requirements
- Demonstrating QuickKitAI's capabilities
- Setting up a tailored solution for your team

I'll be reaching out shortly to discuss next steps.

Best regards,
Sales Team
QuickKitAI""",
}


class SalesAgent(BaseAgent, SkillMixin):
    """Autonomous sales agent for lead outreach and deal tracking — upgraded with Smart Skills."""

    def __init__(self):
        BaseAgent.__init__(self, "sales")
        SkillMixin.__init__(self)

        # Attach skills
        self.attach_skill(skill_registry.get("research") or ResearchSkill())
        self.attach_skill(skill_registry.get("email_generation") or EmailGenerationSkill())
        self.attach_skill(skill_registry.get("lead_scoring") or LeadScoringSkill())

        logger.info("[Sales] Agent initialized with %d skills", len(self._attached_skills))

    def process(self, event_type: str, record: dict, task_id: str) -> dict:
        """Process sales-related events."""

        if event_type == "lead.created":
            return self._handle_new_lead(record, task_id)
        elif event_type == "deal.created":
            return self._handle_new_deal(record, task_id)
        elif event_type == "lead.updated":
            return self._handle_lead_update(record, task_id)
        else:
            return {"action_taken": "noop", "reason": f"Unhandled event type: {event_type}"}

    async def _research_lead(self, lead_name: str, company: str) -> dict:
        """Research a lead using ResearchSkill."""
        result = await self.run_skill("research", {
            "company": company or lead_name,
            "lead_name": lead_name,
            "depth": "quick",
        })
        return result

    async def _generate_email(self, name: str, company: str, industry: str,
                               intent: str = "initial_outreach") -> dict:
        """Generate a personalized email using EmailGenerationSkill."""
        result = await self.run_skill("email_generation", {
            "intent": intent,
            "name": name,
            "company": company,
            "industry": industry or "technology",
            "tone": "professional",
        })
        return result

    async def _score_lead(self, lead_data: dict) -> dict:
        """Score a lead using LeadScoringSkill."""
        result = await self.run_skill("lead_scoring", {
            "leads": [lead_data],
            "scoring_model": "bant",
        })
        return result

    async def _handle_new_lead(self, record: dict, task_id: str) -> dict:
        """Process a new lead — research, generate outreach, score, and act."""
        lead_id = record.get("id", "unknown")
        name = record.get("name", record.get("firstName", "there"))
        email = record.get("email", "")
        company = record.get("company", record.get("companyName", ""))
        industry = record.get("industry", "")

        # 1. Research the lead/company
        research_result = {}
        if company or name:
            research_result = await self._research_lead(name, company)

        # 2. Score the lead
        score_result = await self._score_lead({
            "name": name,
            "company": company,
            "budget": record.get("budget", record.get("estimatedBudget", "")),
            "authority": record.get("role", record.get("title", "")),
            "need": record.get("need", record.get("description", "")),
            "timeline": record.get("timeline", ""),
            "engagement": record.get("interactions", 0),
        })
        scored_leads = score_result.get("scored_leads", [])
        lead_score = scored_leads[0].get("score", 50) if scored_leads else 50
        lead_priority = scored_leads[0].get("priority", "warm") if scored_leads else "warm"

        # 3. Generate personalized email
        email_result = await self._generate_email(
            name, company, industry or research_result.get("company_info", {}).get("industry", ""),
            "initial_outreach",
        )

        # Store lead info in memory
        self.memory.set(f"sales:lead:{lead_id}", {
            "name": name, "email": email, "company": company,
            "score": lead_score, "priority": lead_priority,
            "status": "new", "task_id": task_id,
        })

        # Advanced memory: learn lead info semantically
        self.brain.learn_fact(f"lead:{lead_id}:contact", {
            "name": name, "email": email, "company": company,
            "score": lead_score, "priority": lead_priority,
        }, "leads", importance=0.6)

        # Log activity to Twenty CRM (if we have lead ID and it's real)
        action_note = (
            f"🤖 [Sales Agent Auto] Lead outreach generated\n\n"
            f"**Lead:** {name}\n"
            f"**Company:** {company or 'N/A'}\n"
            f"**Email:** {email or 'N/A'}\n"
            f"**Score:** {lead_score}/100 ({lead_priority})\n\n"
            f"**Research Summary:** {research_result.get('summary', 'N/A')}\n\n"
            f"**Draft Message:**\n{email_result.get('full_email', 'N/A')}"
        )

        if lead_id and lead_id != "unknown" and not lead_id.startswith("test-"):
            try:
                self.retry(self.client.add_note, lead_id, action_note)
            except Exception as e:
                logger.warning("Could not add note to lead %s: %s", lead_id, e)

        # Update lead status in Twenty CRM
        if lead_id and lead_id != "unknown" and not lead_id.startswith("test-"):
            try:
                self.client.update_lead(lead_id, {"leadStatus": "CONTACTED"})
            except Exception as e:
                logger.warning("Could not update lead %s status: %s", lead_id, e)

        # Store in shared memory for other agents
        self.memory.set("agents:latest_lead", {
            "id": lead_id, "name": name, "company": company,
            "status": "contacted", "score": lead_score,
        }, ttl=86400)

        # Send notifications via tools with human approval for high-value leads
        risk_level = 2
        approval_id = None
        if lead_priority == "hot" or (company and any(k in company.lower()
                                        for k in ["corp", "inc", "ltd", "tech", "enterprise"])):
            risk_level = 3
            approval_id = approval_system.request(
                action_type="send_email",
                summary=f"Send outreach to {name} at {company} (Score: {lead_score})",
                details={
                    "to": email or "lead@example.com",
                    "subject": email_result.get("subject", f"New Lead: {name}"),
                    "body": email_result.get("full_email", ""),
                },
                risk_level=risk_level,
                requested_by="sales",
                expiry_minutes=30,
            )
            self.tools.remember(f"approval_needed:{approval_id}", {
                "lead_id": lead_id, "name": name, "company": company,
                "score": lead_score,
            }, "approvals", 0.7)
            logger.info("[Sales] Approval requested: %s for %s (score: %s)",
                        approval_id, name, lead_score)
        else:
            self.tools.send_email(
                email or "lead@example.com",
                email_result.get("subject", f"New Lead: {name} from {company}"),
                email_result.get("full_email", ""),
            )

        self.tools.remember(f"latest_lead_outreach", {
            "lead_id": lead_id, "name": name, "company": company,
            "score": lead_score,
        }, "sales_actions", 0.6)

        return {
            "action_taken": "lead_outreach_generated",
            "lead_id": lead_id,
            "lead_name": name,
            "lead_score": lead_score,
            "lead_priority": lead_priority,
            "research_summary": research_result.get("summary", ""),
            "email_subject": email_result.get("subject", ""),
            "email_preview": email_result.get("body", "")[:200],
            "personalization_score": email_result.get("personalization_score", 0),
            "outreach_ready": True,
            "approval_required": approval_id is not None,
            "approval_id": approval_id,
            "skills_used": list(self._attached_skills.keys()),
        }

    def _handle_new_deal(self, record: dict, task_id: str) -> dict:
        """Process a new deal."""
        deal_id = record.get("id", "unknown")
        name = record.get("name", "Unnamed Deal")
        amount = record.get("amount", 0)
        company = record.get("company", {}).get("name", "") if isinstance(record.get("company"), dict) else ""

        # Generate deal outreach
        message = OUTREACH_TEMPLATES["deal"].format(name=name, company=company or "your company")

        logger.info("[Sales] New deal: %s (%s) — amount: %s", name, deal_id, amount)

        return {
            "action_taken": "deal_tracked",
            "deal_id": deal_id,
            "deal_name": name,
            "amount": amount,
            "skills_used": list(self._attached_skills.keys()),
        }

    def _handle_lead_update(self, record: dict, task_id: str) -> dict:
        """Handle lead updates — check if followup needed."""
        lead_id = record.get("id", "unknown")
        status = record.get("status", record.get("leadStatus", ""))

        if status and status.lower() in ("new", "contacted"):
            return {"action_taken": "noop", "reason": "Lead still active, no action needed"}

        return {"action_taken": "lead_updated", "lead_id": lead_id, "new_status": status}


def main():
    """CLI entry point: called by kanban dispatcher."""
    import asyncio

    if len(sys.argv) < 4:
        print("Usage: sales_agent.py <event_type> <json_record> <task_id>", file=sys.stderr)
        sys.exit(1)

    event_type = sys.argv[1]
    record = json.loads(sys.argv[2])
    task_id = sys.argv[3]

    agent = SalesAgent()

    async def run():
        result = await agent.handle_event(event_type, record, task_id)
        print(json.dumps(result, indent=2, default=str))
        if not result.get("success"):
            sys.exit(1)

    asyncio.run(run())


if __name__ == "__main__":
    main()
