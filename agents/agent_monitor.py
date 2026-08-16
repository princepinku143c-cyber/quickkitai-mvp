#!/usr/bin/env python3
"""
QuickKitAI — Agent Monitor
============================
Tracks agent actions, success/failure, and performance metrics.
Provides:
  - Action logging with structured records
  - Agent health status tracking
  - Success/failure rates
  - Performance metrics (action duration, queue size)

Usage:
    from agents.agent_monitor import AgentMonitor
    monitor = AgentMonitor()
    monitor.log_action("sales", "lead_outreach", "success", lead_id="abc-123")
    status = monitor.get_agent_status("sales")
"""

from __future__ import annotations

import json
import logging
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger("agent_monitor")

ACTION_LOG = Path(__file__).resolve().parent.parent / "data" / "action_log.json"
STATUS_FILE = Path(__file__).resolve().parent.parent / "data" / "agent_status.json"
KANBAN_BOARD = Path(__file__).resolve().parent.parent / "kanban_board.json"


class AgentMonitor:
    """Monitor and track agent actions."""

    def __init__(self):
        self.action_log_path = ACTION_LOG
        self.status_path = STATUS_FILE
        self.kanban_path = KANBAN_BOARD
        self.action_log_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.action_log_path.is_file():
            self._write_actions([])
        if not self.status_path.is_file():
            self._write_status({
                "agents": {},
                "events_processed": 0,
                "actions_taken": 0,
                "success_rate": 1.0,
            })

    def _read_actions(self) -> list[dict]:
        try:
            with open(self.action_log_path) as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return []

    def _write_actions(self, data: list[dict]) -> None:
        tmp = self.action_log_path.with_suffix(".tmp")
        with open(tmp, "w") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp, self.action_log_path)

    def _read_status(self) -> dict:
        try:
            with open(self.status_path) as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return {"agents": {}, "events_processed": 0, "actions_taken": 0, "success_rate": 1.0}

    def _write_status(self, data: dict) -> None:
        tmp = self.status_path.with_suffix(".tmp")
        with open(tmp, "w") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp, self.status_path)

    def log_action(
        self,
        agent_name: str,
        action_type: str,
        status: str,  # success, failure, retry
        **details,
    ) -> dict:
        """Log an agent action and update metrics."""
        action = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "agent": agent_name,
            "action": action_type,
            "status": status,
            "duration_ms": details.pop("duration_ms", None),
            **details,
        }

        # Append to action log (keep last 1000)
        actions = self._read_actions()
        actions.append(action)
        if len(actions) > 1000:
            actions = actions[-1000:]
        self._write_actions(actions)

        # Update agent status
        status_data = self._read_status()
        agent_status = status_data["agents"].setdefault(agent_name, {
            "actions_total": 0,
            "actions_success": 0,
            "actions_failed": 0,
            "last_action": None,
            "last_status": None,
        })
        agent_status["actions_total"] += 1
        agent_status["last_action"] = action["timestamp"]
        agent_status["last_status"] = status

        if status == "success":
            agent_status["actions_success"] += 1
        elif status == "failure":
            agent_status["actions_failed"] += 1

        # Calculate rates
        total = agent_status["actions_total"]
        agent_status["success_rate"] = (
            agent_status["actions_success"] / total if total > 0 else 1.0
        )

        status_data["actions_taken"] += 1
        self._write_status(status_data)

        return action

    def count_event(self) -> None:
        """Increment the event counter."""
        status_data = self._read_status()
        status_data["events_processed"] += 1
        self._write_status(status_data)

    def get_agent_status(self, agent_name: str) -> dict:
        """Get status for a specific agent."""
        status_data = self._read_status()
        return status_data.get("agents", {}).get(agent_name, {
            "actions_total": 0, "actions_success": 0, "actions_failed": 0,
        })

    def get_summary(self) -> dict:
        """Get full monitoring summary."""
        status_data = self._read_status()
        actions = self._read_actions()
        recent = actions[-10:] if actions else []

        # Kanban stats
        kanban = {"pending": 0, "in_progress": 0, "completed": 0}
        if self.kanban_path.is_file():
            try:
                with open(self.kanban_path) as f:
                    board = json.load(f)
                for task in board.get("tasks", []):
                    s = task.get("status", "pending")
                    if s in kanban:
                        kanban[s] += 1
            except Exception:
                pass

        return {
            "agents": status_data.get("agents", {}),
            "events_processed": status_data.get("events_processed", 0),
            "actions_taken": status_data.get("actions_taken", 0),
            "kanban_tasks": kanban,
            "recent_actions": recent,
        }

    def update_kanban_task(self, task_id: str, updates: dict) -> bool:
        """Update a kanban task's status or fields."""
        if not self.kanban_path.is_file():
            return False
        try:
            with open(self.kanban_path) as f:
                board = json.load(f)

            for task in board.get("tasks", []):
                if task.get("id") == task_id:
                    task.update(updates)
                    board["last_updated"] = datetime.now(timezone.utc).isoformat()
                    tmp = self.kanban_path.with_suffix(".tmp")
                    with open(tmp, "w") as f:
                        json.dump(board, f, indent=2)
                    os.replace(tmp, self.kanban_path)
                    return True
            return False
        except Exception:
            return False
