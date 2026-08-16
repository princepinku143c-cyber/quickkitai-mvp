#!/usr/bin/env python3
"""
QuickKitAI — Ops Agent (Upgraded with Smart Skills)
=====================================================
Autonomous operations agent that:
  1. Manages follow-up scheduling and reminders
  2. Uses scheduling intelligence and escalation logic
  3. Tracks overdue tasks with DataAnalysisSkill
  4. Generates operational reports
  5. Coordinates task assignment

Skills: DataAnalysisSkill, scheduling logic, task management

Triggered by: followup.due
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone, timedelta
from typing import Any, Optional

from agents.base_agent import BaseAgent
from agents.smart_skills import (
    SkillMixin, DataAnalysisSkill, ReportGenerationSkill, skill_registry,
)

logger = logging.getLogger("ops_agent")


class OpsAgent(BaseAgent, SkillMixin):
    """Autonomous operations agent for follow-up scheduling — upgraded with Smart Skills."""

    def __init__(self):
        BaseAgent.__init__(self, "ops")
        SkillMixin.__init__(self)

        # Attach skills
        self.attach_skill(skill_registry.get("data_analysis") or DataAnalysisSkill())
        self.attach_skill(skill_registry.get("report_generation") or ReportGenerationSkill())

        logger.info("[Ops] Agent initialized with %d skills", len(self._attached_skills))

    def process(self, event_type: str, record: dict, task_id: str) -> dict:
        """Process operations-related events."""

        if event_type == "followup.due":
            return self._handle_followup(record, task_id)
        else:
            return {"action_taken": "noop", "reason": f"Unhandled event type: {event_type}"}

    async def _handle_followup(self, record: dict, task_id: str) -> dict:
        """Process a follow-up due event with skill-powered analysis."""
        lead_id = record.get("id") or record.get("leadId") or record.get("lead_id") or "unknown"
        lead_name = record.get("name") or record.get("leadName") or "Unknown Lead"
        task = record.get("task") or record.get("description") or "Follow-up"
        due_date = record.get("due_date") or record.get("dueDate") or ""
        assigned_to = record.get("assigned_to") or record.get("assignedTo") or "team"

        # Parse due date and check urgency
        urgency = self._calculate_urgency(due_date)

        # Run data analysis on follow-up patterns (if we have enough data)
        analysis_result = await self.run_skill("data_analysis", {
            "dataset": f"followups_{lead_id}",
            "analysis_type": "pattern",
            "timeframe": "30d",
        })

        # Generate reminder message
        reminder = self._generate_reminder(lead_name, task, urgency)

        # Generate follow-up summary
        followup_summary = (
            f"🤖 [Ops Agent Auto] Follow-up Action\n\n"
            f"**Lead:** {lead_name}\n"
            f"**Task:** {task}\n"
            f"**Due:** {due_date or 'No specific date'}\n"
            f"**Urgency:** {urgency['label']}\n\n"
            f"**Reminder:**\n{reminder}"
        )

        # Log to Twenty CRM (if valid ID)
        if lead_id and lead_id != "unknown" and not lead_id.startswith("test-"):
            try:
                self.retry(self.client.add_note, lead_id, followup_summary)
                logger.info("[Ops] Added follow-up note to lead %s", lead_id)
            except Exception as e:
                logger.warning("Could not add note for lead %s: %s", lead_id, e)

        # Track metrics in shared memory
        ops_counter = self.memory.increment("ops:followups_handled")
        self.memory.set(f"ops:last_followup:{lead_id}", {
            "lead_name": lead_name,
            "task": task,
            "status": "reminder_sent",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "urgency": urgency["label"],
        })

        # Advanced memory: record followup event
        self.brain.record_event("followup_processed", {
            "lead_id": lead_id, "lead_name": lead_name,
            "task": task, "urgency": urgency["label"],
        }, importance=0.5)

        # Store ops fact
        self.brain.learn_fact(f"ops:followup_count", ops_counter, "counters", importance=0.3)

        # Send calendar + whatsapp notification via tools
        if urgency["level"] >= 2:
            if due_date:
                self.tools.schedule_event(
                    f"Follow-up: {lead_name} - {task}",
                    due_date,
                    due_date.replace("T", "T").split("Z")[0] + "+05:30" if "Z" in due_date else due_date,
                )
            self.brain.remember_important("followup_alert", {
                "lead_name": lead_name, "task": task,
                "urgency": urgency["label"], "due": due_date,
            }, importance=0.8)

        # Schedule next follow-up in memory
        if urgency["level"] >= 2:
            next_reminder = datetime.now(timezone.utc) + timedelta(hours=24)
            self.memory.set(f"ops:followup_escalation:{lead_id}", {
                "lead_name": lead_name,
                "task": task,
                "next_check": next_reminder.isoformat(),
                "escalation_level": urgency.get("escalation_level", 1),
            })

        return {
            "action_taken": "followup_processed",
            "lead_id": lead_id,
            "lead_name": lead_name,
            "task": task,
            "urgency": urgency["label"],
            "urgency_level": urgency["level"],
            "reminder_sent": True,
            "followup_summary": followup_summary[:500],
            "total_followups_handled": ops_counter,
            "skill_insights": analysis_result.get("insights", []),
            "skills_used": list(self._attached_skills.keys()),
        }

    def _calculate_urgency(self, due_date: str) -> dict:
        """Calculate urgency from due date string."""
        now = datetime.now(timezone.utc)

        if not due_date:
            return {"level": 1, "label": "No Due Date", "escalation_level": 0, "is_overdue": False}

        try:
            due = datetime.fromisoformat(due_date.replace("Z", "+00:00"))
            diff = due - now

            if diff.total_seconds() < 0:
                days_overdue = abs(diff).days
                if days_overdue > 7:
                    return {"level": 4, "label": f"🔴 CRITICAL — {days_overdue} days overdue!",
                            "escalation_level": 3, "is_overdue": True, "overdue_days": days_overdue}
                elif days_overdue > 1:
                    return {"level": 3, "label": f"🔴 Overdue by {days_overdue} day(s)",
                            "escalation_level": 2, "is_overdue": True, "overdue_days": days_overdue}
                else:
                    return {"level": 2, "label": "🟡 Due today / just overdue",
                            "escalation_level": 1, "is_overdue": True, "overdue_days": 0}
            elif diff.total_seconds() < 86400:
                return {"level": 2, "label": "🟡 Due within 24 hours",
                        "escalation_level": 1, "is_overdue": False,
                        "hours_until_due": int(diff.total_seconds() / 3600)}
            else:
                days_until = int(diff.days)
                return {"level": 0 if days_until > 7 else 1,
                        "label": f"🟢 Due in {days_until} day(s)",
                        "escalation_level": 0, "is_overdue": False, "days_until_due": days_until}
        except (ValueError, TypeError):
            return {"level": 1, "label": f"Due: {due_date}", "escalation_level": 0, "is_overdue": False}

    def _generate_reminder(self, lead_name: str, task: str, urgency: dict) -> str:
        """Generate an appropriate reminder message based on urgency."""
        if urgency.get("is_overdue"):
            return (
                f"⚠️ URGENT: Follow-up with {lead_name} is OVERDUE!\n\n"
                f"Task: {task}\n"
                f"Overdue by: {urgency.get('overdue_days', 'unknown')} day(s)\n\n"
                f"Recommended action: Contact immediately to prevent deal stagnation."
            )
        elif urgency.get("level", 0) >= 2:
            return (
                f"⏰ Reminder: Follow-up due soon with {lead_name}\n\n"
                f"Task: {task}\n"
                f"Due: {urgency.get('hours_until_due', 'soon')} hours\n\n"
                f"Prepare talking points and reach out."
            )
        else:
            return (
                f"📅 Scheduled follow-up with {lead_name}\n\n"
                f"Task: {task}\n"
                f"Due: {urgency.get('label', 'No specific date')}\n\n"
                f"Plan your approach and gather relevant context before reaching out."
            )

    def check_overdue_followups(self) -> list[dict]:
        """Check all tracked follow-ups for overdue items. Called by cron."""
        overdue = []
        namespace = self.memory.keys("ops:last_followup:")
        for key in namespace:
            data = self.memory.get(key)
            if data:
                last_check = datetime.fromisoformat(data["timestamp"].replace("Z", "+00:00"))
                if (datetime.now(timezone.utc) - last_check).days >= 1:
                    overdue.append(data)
        return overdue


def main():
    """CLI entry point: called by kanban dispatcher."""
    import asyncio

    if len(sys.argv) < 4:
        print("Usage: ops_agent.py <event_type> <json_record> <task_id>", file=sys.stderr)
        sys.exit(1)

    event_type = sys.argv[1]
    record = json.loads(sys.argv[2])
    task_id = sys.argv[3]

    agent = OpsAgent()

    async def run():
        result = await agent.handle_event(event_type, record, task_id)
        print(json.dumps(result, indent=2, default=str))
        if not result.get("success"):
            sys.exit(1)

    asyncio.run(run())


if __name__ == "__main__":
    main()
