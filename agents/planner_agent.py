#!/usr/bin/env python3
"""
QuickKitAI — Planner Agent
============================
Autonomous planner that:
  1. Accepts high-level goals
  2. Decomposes into subtasks using structured templates
  3. Assigns subtasks to registered agents via Task Queue
  4. Tracks dependencies and estimated timelines
  5. Monitors execution and reports milestones

Triggered by: plan.create

Usage:
    from agents.planner_agent import PlannerAgent
    planner = PlannerAgent()
    plan = planner.process("plan.create", {
        "goal": "Run a Q3 outreach campaign",
        "context": {"industry": "SaaS", "target_leads": 50}
    }, "task-001")
"""

from __future__ import annotations

import json
import logging
import sys
import time
import uuid
from datetime import datetime, timezone, timedelta
from typing import Any, Optional

from agents.base_agent import BaseAgent
from agents.task_queue import task_queue
from agents.agent_registry import agent_registry

logger = logging.getLogger("planner_agent")

# ── Planning Templates ──────────────────────────────────────────────────

PLANNING_TEMPLATES = {
    "sales_outreach": {
        "label": "Sales Outreach Campaign",
        "description": "Run a multi-channel outreach campaign to generate leads",
        "subtasks": [
            {"action": "identify_targets", "agent": "sales", "description": "Identify target leads from CRM", "estimated_minutes": 10},
            {"action": "generate_outreach", "agent": "sales", "description": "Generate personalized outreach messages", "estimated_minutes": 15},
            {"action": "send_campaign", "agent": "sales", "description": "Send outreach via email/whatsapp", "estimated_minutes": 30},
            {"action": "track_responses", "agent": "ops", "description": "Track and log response rates", "estimated_minutes": 10},
            {"action": "followup_reminders", "agent": "ops", "description": "Schedule followup reminders", "estimated_minutes": 5},
            {"action": "analyze_results", "agent": "intel", "description": "Analyze campaign performance", "estimated_minutes": 15},
        ],
    },
    "deal_acceleration": {
        "label": "Deal Acceleration Plan",
        "description": "Accelerate deals in pipeline towards closure",
        "subtasks": [
            {"action": "review_pipeline", "agent": "intel", "description": "Review all active deals and identify bottlenecks", "estimated_minutes": 15},
            {"action": "priority_outreach", "agent": "sales", "description": "Prioritized outreach to high-value deals", "estimated_minutes": 20},
            {"action": "schedule_demos", "agent": "ops", "description": "Schedule demos and meetings for warm leads", "estimated_minutes": 15},
            {"action": "risk_assessment", "agent": "intel", "description": "Assess risks for stalled deals", "estimated_minutes": 10},
            {"action": "followup_plan", "agent": "ops", "description": "Create followup plan for each deal stage", "estimated_minutes": 10},
        ],
    },
    "lead_management": {
        "label": "Lead Management Workflow",
        "description": "Process, qualify, and nurture new leads",
        "subtasks": [
            {"action": "capture_leads", "agent": "sales", "description": "Capture and log all new leads", "estimated_minutes": 10},
            {"action": "qualify_leads", "agent": "sales", "description": "BANT qualification for each lead", "estimated_minutes": 20},
            {"action": "assign_priority", "agent": "intel", "description": "Score and assign priority to leads", "estimated_minutes": 10},
            {"action": "initial_outreach", "agent": "sales", "description": "Send initial outreach to qualified leads", "estimated_minutes": 20},
            {"action": "schedule_followups", "agent": "ops", "description": "Schedule followup tasks for each lead", "estimated_minutes": 10},
        ],
    },
    "market_intel": {
        "label": "Market Intelligence Report",
        "description": "Gather competitive intelligence and market analysis",
        "subtasks": [
            {"action": "competitor_scan", "agent": "intel", "description": "Scan competitor activity and pricing", "estimated_minutes": 20},
            {"action": "deal_patterns", "agent": "intel", "description": "Identify patterns in won/lost deals", "estimated_minutes": 15},
            {"action": "opportunity_analysis", "agent": "intel", "description": "Analyze top opportunities by value/stage", "estimated_minutes": 10},
            {"action": "summary_report", "agent": "sales", "description": "Compile findings into actionable report", "estimated_minutes": 10},
        ],
    },
    "custom": {
        "label": "Custom Plan",
        "description": "User-defined plan with custom subtasks",
        "subtasks": [],  # Filled dynamically
    },
}


class PlannerAgent(BaseAgent):
    """Autonomous planner that decomposes goals into agent tasks."""

    def __init__(self):
        super().__init__("planner")

    def process(self, event_type: str, record: dict, task_id: str) -> dict:
        """Process planning requests."""
        if event_type == "plan.create":
            return self._create_plan(record, task_id)
        elif event_type == "plan.status":
            return self._check_plan_status(record, task_id)
        else:
            return {"action_taken": "noop", "reason": f"Unhandled: {event_type}"}

    def _create_plan(self, record: dict, task_id: str) -> dict:
        """Create a new plan from a goal."""
        goal = record.get("goal", "").lower()
        context = record.get("context", {})

        # Detect goal type
        plan_type = self._detect_goal_type(goal, context)
        template = PLANNING_TEMPLATES.get(plan_type, PLANNING_TEMPLATES["custom"])

        # Generate plan ID
        plan_id = f"plan-{uuid.uuid4().hex[:8]}"

        # Build subtasks from template
        subtasks = self._build_subtasks(template, plan_id, goal, context)

        # Calculate timeline
        total_minutes = sum(s.get("estimated_minutes", 10) for s in subtasks)
        estimated_completion = (
            datetime.now(timezone.utc) + timedelta(minutes=total_minutes)
        ).isoformat()

        # Register plan in memory
        plan_data = {
            "plan_id": plan_id,
            "goal": goal,
            "type": plan_type,
            "label": template["label"],
            "subtasks": subtasks,
            "total_subtasks": len(subtasks),
            "completed_subtasks": 0,
            "status": "created",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "estimated_completion": estimated_completion,
        }
        self.memory.set(f"plans:{plan_id}", plan_data)
        self.brain.remember_important("plan_created", {
            "plan_id": plan_id, "goal": goal,
            "type": plan_type, "subtasks": len(subtasks),
        }, importance=0.8)

        # Enqueue subtasks to task queue
        enqueued = 0
        for i, subtask in enumerate(subtasks):
            dep_ids = [subtasks[d]["task_id"] for d in subtask.get("depends_on", [])
                       if d < len(subtasks)]
            t_id = task_queue.enqueue(
                subtask["agent"],
                subtask["action"],
                {
                    "plan_id": plan_id,
                    "step": i + 1,
                    "subtask": subtask["description"],
                    "goal": goal,
                    "context": context,
                    "parent_task_id": task_id,
                    "depends_on": dep_ids,
                },
                priority=subtask.get("priority", 5),
                depends_on=dep_ids,
            )
            subtask["task_id"] = t_id
            enqueued += 1

        # Update plan with task IDs
        plan_data["subtasks"] = subtasks
        plan_data["status"] = "in_progress"
        self.memory.set(f"plans:{plan_id}", plan_data)

        # Record events
        self.brain.record_event("plan_created", {
            "plan_id": plan_id, "goal": goal,
            "type": plan_type, "subtasks": enqueued,
        }, importance=0.8)

        logger.info("[Planner] Plan %s created: %s (%d subtasks)", plan_id, goal, enqueued)

        return {
            "action_taken": "plan_created",
            "plan_id": plan_id,
            "goal": goal,
            "plan_type": plan_type,
            "label": template["label"],
            "subtasks_count": enqueued,
            "subtasks": subtasks,
            "estimated_completion": estimated_completion,
            "total_estimated_minutes": total_minutes,
        }

    def _detect_goal_type(self, goal: str, context: dict) -> str:
        """Detect planning template based on goal keywords."""
        keywords = {
            "sales_outreach": ["outreach", "campaign", "cold", "prospecting", "generate lead"],
            "deal_acceleration": ["accelerate", "close deal", "pipeline", "negotiation", "won"],
            "lead_management": ["lead", "qualif", "nurtur", "capture", "inbound"],
            "market_intel": ["intel", "competitor", "market", "research", "analyze", "report"],
        }

        for plan_type, words in keywords.items():
            if any(w in goal for w in words):
                return plan_type

        # Check context hints
        hint = context.get("type", "")
        if hint in PLANNING_TEMPLATES:
            return hint

        return "custom"

    def _build_subtasks(self, template: dict, plan_id: str,
                        goal: str, context: dict) -> list[dict]:
        """Build subtask list with dependencies and priorities."""
        subtasks = []
        available_agents = {a["name"] for a in agent_registry.list_agents().values()
                           if a.get("status") in ("idle", "healthy")}

        for i, st in enumerate(template["subtasks"]):
            agent = st["agent"]

            # Check if agent is available
            if agent not in available_agents:
                logger.warning("[Planner] Agent '%s' not registered. Using fallback.", agent)
                # Try to find any agent that handles similar actions
                capable = agent_registry.find_agents_for_event(st["action"])
                if capable:
                    agent = capable[0]["name"]

            subtask = {
                "step": i + 1,
                "agent": agent,
                "action": st["action"],
                "description": st["description"],
                "estimated_minutes": st.get("estimated_minutes", 10),
                "priority": 1 if i < 2 else (5 if i < 4 else 10),
                "depends_on": [i - 1] if i > 0 else [],
                "depends_on_agents": [],
                "task_id": None,
                "status": "pending",
            }
            subtasks.append(subtask)

        return subtasks

    def _check_plan_status(self, record: dict, task_id: str) -> dict:
        """Check status of an existing plan."""
        plan_id = record.get("plan_id", "")
        plan_data = self.memory.get(f"plans:{plan_id}")

        if not plan_data:
            return {"action_taken": "not_found", "plan_id": plan_id, "error": "Plan not found"}

        # Check task queue for subtask statuses
        subtasks = plan_data.get("subtasks", [])
        completed = 0
        for s in subtasks:
            t_id = s.get("task_id")
            if t_id:
                status = task_queue.get_status(t_id)
                if status == "completed":
                    completed += 1
                    s["status"] = "completed"
                elif status == "failed":
                    s["status"] = "failed"
                elif status == "in_progress":
                    s["status"] = "in_progress"

        plan_data["completed_subtasks"] = completed
        plan_data["status"] = "completed" if completed == len(subtasks) else "in_progress"

        self.memory.set(f"plans:{plan_id}", plan_data)

        progress_pct = round(completed / max(len(subtasks), 1) * 100, 1)

        return {
            "action_taken": "plan_status_check",
            "plan_id": plan_id,
            "status": plan_data["status"],
            "progress_pct": progress_pct,
            "subtasks_completed": f"{completed}/{len(subtasks)}",
            "subtasks": subtasks,
        }


def register_planner():
    """Register planner agent in the registry."""
    agent_registry.register(
        "planner", ["plan.create", "plan.status"],
        description="Goal decomposition, subtask planning, plan monitoring",
        priority=0,  # Highest priority
        max_concurrent=2,
    )
    logger.info("[Planner] Registered in agent registry: planner")


def main():
    """CLI entry point."""
    if len(sys.argv) < 4:
        print("Usage: planner_agent.py <event_type> <json_record> <task_id>", file=sys.stderr)
        sys.exit(1)

    event_type = sys.argv[1]
    record = json.loads(sys.argv[2])
    task_id = sys.argv[3]

    agent = PlannerAgent()
    result = agent.handle_event(event_type, record, task_id)
    print(json.dumps(result, indent=2))

    if not result.get("success"):
        sys.exit(1)


if __name__ == "__main__":
    main()
