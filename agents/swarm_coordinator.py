#!/usr/bin/env python3
"""
QuickKitAI — Swarm Coordinator
=================================
Central orchestration hub that:
  1. Receives all incoming events
  2. Uses Agent Registry to find capable agents
  3. Uses Load Balancer to select best agent
  4. Enqueues tasks to Task Queue
  5. Monitors task completion
  6. Broadcasts events via Event Bus
  7. Updates kanban board

This is the brain of the multi-agent system.

Usage:
    from agents.swarm_coordinator import SwarmCoordinator
    coordinator = SwarmCoordinator()
    result = coordinator.handle_event("lead.created", record)
"""

from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from agents.agent_registry import agent_registry
from agents.task_queue import task_queue
from agents.event_bus import event_bus
from agents.agent_memory import AgentMemory
from agents.agent_monitor import AgentMonitor
from agents.advanced_memory import AdvancedMemory
from agents.tool_registry import tools
from agents.planner_agent import PlannerAgent, register_planner
from agents.security import rbac, rate_limiter, api_keys, audit_log, SecurityError
from agents.self_healing import health_monitor, recovery_engine, guardian, dlq_processor, process_guardian, audit_healing
from agents.learning_system import learning_engine

logger = logging.getLogger("swarm_coordinator")

ROOT = Path(__file__).resolve().parent.parent
DISPATCHER = ROOT / "kanban_dispatcher.sh"
KANBAN_BOARD = ROOT / "kanban_board.json"


class SwarmCoordinator:
    """Central swarm coordinator for multi-agent orchestration."""

    def __init__(self):
        self.memory = AgentMemory()
        self.monitor = AgentMonitor()
        self.brain = AdvancedMemory()
        self.planner = PlannerAgent()
        self.tools = tools

    def handle_event(self, event_type: str, record: dict, source: str = "webhook") -> dict:
        """
        Main entry point for all incoming events.
        Routes to appropriate agents with load balancing.
        """
        start = time.time()
        event_id = f"{event_type}-{int(time.time())}"
        logger.info("[Coordinator] Event: %s (id=%s)", event_type, event_id)

        # ─── L9: Self-Healing — heartbeat + circuit check ─────────
        entity = record.get("agent", record.get("source", source))
        health_monitor.heartbeat("coordinator")

        # Circuit breaker check — skip if agent circuit is open
        if entity in ("sales", "intel", "ops", "planner"):
            if not health_monitor.is_healthy(entity):
                logger.warning("[SelfHeal] Circuit open for %s — using fallback", entity)
                audit_healing("circuit_open", {"agent": entity, "event": event_type})
                return {
                    "status": "circuit_open",
                    "event_id": event_id,
                    "agent": entity,
                    "error": f"Circuit breaker open for {entity}. Recovery in progress.",
                    "duration_ms": 0,
                }

        # ─── L7: Security Checks ─────────────────────────────
        # Map event_type to RBAC resource namespace (e.g. "lead.created" → "lead")
        resource_ns = event_type.split(".")[0] if "." in event_type else event_type

        # RBAC check: entity must have ANY permission for this resource namespace
        # This matches patterns like "lead:read", "lead:write", "lead:*" etc.
        if not rbac.check_namespace(entity, resource_ns):
            audit_log("access.denied", {
                "entity": entity, "resource": resource_ns, "event_type": event_type,
            }, "security", entity)
            logger.warning("[Security] %s denied namespace '%s' for event %s",
                           entity, resource_ns, event_type)
            return {
                "status": "denied", "event_id": event_id,
                "error": f"Access denied: {entity} cannot access {resource_ns}",
                "duration_ms": 0,
            }

        # Rate limit check
        if not rate_limiter.check(entity, f"event:{event_type}"):
            remaining = rate_limiter.remaining(entity, f"event:{event_type}")
            logger.warning("[Security] %s rate-limited for %s", entity, event_type)
            return {
                "status": "rate_limited", "event_id": event_id,
                "error": f"Rate limited. Remaining: {remaining}",
                "duration_ms": 0,
            }

        # Audit log the event
        audit_log("event.ingest", {
            "event_type": event_type, "event_id": event_id,
            "entity": entity, "summary": self._summarize(record),
        }, source, entity)

        # 0. Route plan.* events directly to Planner Agent
        if event_type in ("plan.create", "plan.status"):
            execution = self._execute_inprocess(self.planner, event_type, record, event_id)
            return {
                "status": "processed" if execution.get("success") else "failed",
                "event_id": event_id,
                "agent": "planner",
                "duration_ms": int((time.time() - start) * 1000),
                "result": execution,
            }

        # 1. Log event
        self.monitor.count_event()
        self.memory.set(f"events:last:{event_type}", {
            "id": event_id,
            "time": datetime.now(timezone.utc).isoformat(),
            "record_summary": self._summarize(record),
        }, ttl=3600)

        # Record in advanced memory
        self.brain.record_event(f"coordinator:{event_type}", {
            "event_id": event_id,
            "source": source,
            "summary": self._summarize(record),
        }, importance=0.6)

        # 2. Find capable agents via registry
        capable = agent_registry.find_agents_for_event(event_type)

        if not capable:
            logger.info("[Coordinator] No registered agent for '%s'. Using kanban dispatcher.", event_type)
            return self._fallback_dispatch(event_type, record, event_id)

        # 3. Load balance: pick best agent
        selected = self._load_balance(capable, event_type)

        if not selected:
            logger.warning("[Coordinator] All agents busy for '%s'. Queuing.", event_type)
            task_queue.enqueue("any", event_type, record, priority=5)
            return {"status": "queued", "reason": "All agents busy", "event_id": event_id}

        # 4. Enqueue task for selected agent
        task_id = task_queue.enqueue(
            selected["name"], event_type, record,
            priority=selected.get("priority", 5),
        )

        # 5. Increment agent load
        agent_registry.increment_load(selected["name"])

        # 6. Broadcast on event bus (agent-to-agent communication)
        event_bus.publish(event_type, {
            "event_id": event_id,
            "task_id": task_id,
            "record": record,
            "assigned_agent": selected["name"],
        }, source="coordinator")

        # 7. Execute the agent task
        execution = self._execute_agent(selected["name"], event_type, record, task_id)

        # 8. Update kanban
        self._update_kanban(task_id, event_type, record, execution)

        # 9. Record result in registry
        duration_ms = int((time.time() - start) * 1000)
        agent_registry.record_task_result(
            selected["name"],
            execution.get("success", False),
            duration_ms,
        )
        agent_registry.heartbeat(selected["name"])

        # 10. If failed, let event bus know so other agents can react
        if not execution.get("success"):
            event_bus.publish(f"{event_type}.failed", {
                "event_id": event_id,
                "task_id": task_id,
                "agent": selected["name"],
                "error": execution.get("error", "Unknown"),
            }, source="coordinator")
            # Retry via task queue
            task_queue.fail(task_id, execution.get("error", "Unknown"), auto_retry=True)
            # L10: Record failure outcome
            learning_engine.record_outcome(
                agent=selected["name"],
                action_type=event_type,
                context={"event_id": event_id, "record_summary": self._summarize(record)},
                result={"success": False, "error": str(execution.get("output", ""))},
                reward=-30,
            )
        else:
            # L10: Record success outcome
            learning_engine.record_outcome(
                agent=selected["name"],
                action_type=event_type,
                context={"event_id": event_id, "record_summary": self._summarize(record)},
                result={"success": True, "output_summary": str(execution.get("output", {}))[:200]},
                reward=20,
            )

        # L10: Get recommendation for next time
        recommendation = learning_engine.get_recommendation(selected["name"], event_type)

        return {
            "status": "processed" if execution.get("success") else "failed",
            "event_id": event_id,
            "event_type": event_type,
            "agent": selected["name"],
            "task_id": task_id,
            "result": execution,
            "duration_ms": duration_ms,
        }

    def _load_balance(self, capable: list[dict], event_type: str) -> Optional[dict]:
        """
        Load balancer: pick the best agent.
        Strategy: least-loaded + highest priority.
        """
        if not capable:
            return None

        # Filter to agents with capacity
        available = [a for a in capable if a["load"] < a["max_concurrent"]]

        if not available:
            # All busy — check if any have pending queue < 2
            for a in capable:
                pending = task_queue.pending_count(a["name"])
                if pending < 2:
                    return a
            return None

        # Pick lowest load, then highest priority (lowest number)
        available.sort(key=lambda x: (x["load"], x["priority"]))
        return available[0]

    def _execute_inprocess(self, agent: Any, event_type: str, record: dict, task_id: str) -> dict:
        """Execute an agent's process method in-process (no subprocess)."""
        try:
            result = agent.process(event_type, record, task_id)
            return {"success": True, "output": result}
        except Exception as e:
            logger.error("[Coordinator] In-process agent failed: %s", e)
            return {"success": False, "error": str(e)[:500]}

    def _execute_agent(self, agent_name: str, event_type: str, record: dict, task_id: str) -> dict:
        """Execute the agent script using -m pattern to fix module imports."""
        agent_module = f"agents.{agent_name}_agent"

        try:
            record_json = json.dumps(record)
            result = subprocess.run(
                [sys.executable, "-m", agent_module, event_type, record_json, task_id],
                capture_output=True, text=True, timeout=60, cwd=str(ROOT),
            )

            if result.returncode == 0 and result.stdout.strip():
                output = json.loads(result.stdout.strip())
                return {"success": True, "output": output}

            if result.stderr:
                return {"success": False, "error": result.stderr.strip()[:500]}

            return {"success": True, "output": {"action_taken": "dispatched"}}

        except json.JSONDecodeError:
            return {"success": True, "output": {"action_taken": "executed", "raw": result.stdout[:200]}}
        except subprocess.TimeoutExpired:
            return {"success": False, "error": "Agent execution timed out"}
        except Exception as e:
            return {"success": False, "error": str(e)[:500]}

    def _run_dispatcher(self, event_type: str, record: dict, task_id: str) -> dict:
        """Fallback: run kanban dispatcher."""
        return self._execute_agent("kanban_dispatcher", event_type, record, task_id)

    def _fallback_dispatch(self, event_type: str, record: dict, event_id: str) -> dict:
        """Fallback when no agent registered: use kanban dispatcher directly."""
        task_id = f"fallback-{int(time.time())}"
        result = self._run_dispatcher(event_type, record, task_id)
        return {
            "status": "dispatched",
            "event_id": event_id,
            "task_id": task_id,
            "agent": "kanban_dispatcher",
            "result": result,
        }

    def _update_kanban(self, task_id: str, event_type: str, record: dict, execution: dict) -> None:
        """Update kanban board with event and execution result."""
        try:
            if not KANBAN_BOARD.is_file():
                return

            with open(KANBAN_BOARD) as f:
                board = json.load(f)

            task_status = "completed" if execution.get("success") else "failed"
            board.setdefault("tasks", []).append({
                "id": task_id,
                "event": event_type,
                "record_id": record.get("id", "unknown"),
                "status": task_status,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "result": execution.get("output", execution),
            })

            board["last_updated"] = datetime.now(timezone.utc).isoformat()
            board["total_events"] = board.get("total_events", 0) + 1

            tmp = KANBAN_BOARD.with_suffix(".tmp")
            with open(tmp, "w") as f:
                json.dump(board, f, indent=2)
            os.replace(tmp, KANBAN_BOARD)

        except Exception as e:
            logger.warning("[Coordinator] Kanban update failed: %s", e)

    def _summarize(self, record: dict) -> dict:
        return {k: record.get(k) for k in ["id", "name", "email", "company", "stage", "amount"] if k in record}


def register_default_agents():
    """Register all QuickKitAI agents in the registry."""
    agent_registry.register(
        "sales", ["lead.created", "lead.updated", "deal.created"],
        description="Lead outreach, deal tracking, email generation",
        priority=1, max_concurrent=3,
    )
    agent_registry.register(
        "intel", ["deal.stage.updated", "opportunity.updated"],
        description="Deal analysis, risk detection, insights",
        priority=2, max_concurrent=2,
    )
    agent_registry.register(
        "ops", ["followup.due", "task.reminder"],
        description="Follow-up processing, reminders, escalation",
        priority=3, max_concurrent=4,
    )
    register_planner()

    # Assign RBAC roles to agents
    rbac.assign_role("sales", "agent_sales")
    rbac.assign_role("intel", "agent_intel")
    rbac.assign_role("ops", "agent_ops")
    rbac.assign_role("planner", "agent_planner")
    rbac.assign_role("webhook", "operator")
    rbac.assign_role("admin", "admin")

    logger.info("[Coordinator] Registered default agents: sales, intel, ops, planner")
    logger.info("[Security] RBAC roles assigned for all agents")
