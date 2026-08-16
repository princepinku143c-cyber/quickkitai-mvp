#!/usr/bin/env python3
"""
QuickKitAI — Base Agent
=========================
Abstract base class for all autonomous agents.
Provides:
  - Retry logic with exponential backoff
  - Twenty CRM API access
  - Memory access
  - Action monitoring
  - Kanban task management

Usage:
    class SalesAgent(BaseAgent):
        def process(self, event_type, record):
            # agent logic here
            pass
"""

from __future__ import annotations

import json
import logging
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from agents.twenty_client import TwentyClient
from agents.agent_memory import AgentMemory
from agents.agent_monitor import AgentMonitor
from agents.advanced_memory import AdvancedMemory
from agents.tool_registry import tools

logger = logging.getLogger("base_agent")


class BaseAgent:
    """Abstract base agent with shared infrastructure."""

    def __init__(self, agent_name: str):
        self.agent_name = agent_name
        self.client = TwentyClient()
        self.memory = AgentMemory()
        self.brain = AdvancedMemory()  # Long-term + episodic + semantic memory
        self.tools = tools  # Unified tool registry (email, whatsapp, calendar...)
        self.monitor = AgentMonitor()
        self.max_retries = 3
        self.base_delay = 1.0

    def retry(self, fn, *args, **kwargs):
        """Execute with exponential backoff retry."""
        last_error = None
        for attempt in range(self.max_retries):
            try:
                return fn(*args, **kwargs)
            except Exception as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    delay = self.base_delay * (2 ** attempt)
                    logger.warning(
                        "[%s] Retry %d/%d after %.1fs: %s",
                        self.agent_name, attempt + 1, self.max_retries, delay, e,
                    )
                    time.sleep(delay)
        raise last_error

    def process(self, event_type: str, record: dict, task_id: str) -> dict:
        """Process an event. Override in subclass."""
        raise NotImplementedError

    def handle_event(self, event_type: str, record: dict, task_id: str) -> dict:
        """Handle an incoming event with monitoring and retry."""
        start = time.time()

        # Record in episodic memory
        self.brain.record_event(event_type, {
            "task_id": task_id,
            "record_summary": self._summarize_record(record),
        }, importance=0.5)

        # Learn agent fact
        self.brain.learn_fact(f"agent:{self.agent_name}:last_event", {
            "event_type": event_type, "task_id": task_id,
        }, "agent_state", importance=0.3)

        # Log to memory that this agent received an event
        self.memory.increment(f"{self.agent_name}:events_handled")
        self.memory.set(f"{self.agent_name}:last_event", {
            "event_type": event_type,
            "task_id": task_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }, ttl=3600)  # Keep last event for 1 hour

        try:
            result = self.process(event_type, record, task_id)
            duration_ms = int((time.time() - start) * 1000)

            action = self.monitor.log_action(
                self.agent_name,
                event_type,
                "success",
                task_id=task_id,
                duration_ms=duration_ms,
                record_summary=self._summarize_record(record),
            )

            # Update kanban task status
            self.monitor.update_kanban_task(task_id, {
                "status": "in_progress",
                "agent_action": result.get("action_taken", "none"),
                "action_time": datetime.now(timezone.utc).isoformat(),
            })

            logger.info(
                "[%s] ✓ %s → %s (%dms)",
                self.agent_name, event_type, result.get("action_taken", "ok"), duration_ms,
            )

            return {"success": True, **result}

        except Exception as e:
            duration_ms = int((time.time() - start) * 1000)
            tb = traceback.format_exc()

            self.monitor.log_action(
                self.agent_name,
                event_type,
                "failure",
                task_id=task_id,
                error=str(e),
                duration_ms=duration_ms,
            )

            self.monitor.update_kanban_task(task_id, {
                "status": "pending",
                "error": str(e),
                "retry_count": self.memory.increment("task:retry_count"),
            })

            logger.error(
                "[%s] ✗ %s failed after %dms: %s\n%s",
                self.agent_name, event_type, duration_ms, e, tb,
            )

            return {"success": False, "error": str(e)}

    def _summarize_record(self, record: dict) -> dict:
        """Extract key fields from a record for logging."""
        keys = ["id", "name", "email", "company", "phone", "amount", "stage"]
        return {k: record.get(k) for k in keys if k in record}

    def _get_lead_info(self, lead_id: str) -> Optional[dict]:
        """Fetch lead details from Twenty CRM with retry."""
        return self.retry(self.client.get_lead, lead_id)

    def _get_deal_info(self, deal_id: str) -> Optional[dict]:
        """Fetch deal details from Twenty CRM with retry."""
        return self.retry(self.client.get_deal, deal_id)
