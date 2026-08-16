#!/usr/bin/env python3
"""
QuickKitAI — Task Queue
=========================
Distributed task queue for agent workflows.
Features:
  - Priority-based queuing
  - FIFO within same priority
  - Deferred tasks (schedule for later)
  - Task status tracking (queued, running, completed, failed)
  - Dead letter queue for failed tasks

Usage:
    from agents.task_queue import task_queue
    task_id = task_queue.enqueue("sales", "lead.created", record, priority=1)
    task = task_queue.dequeue("sales")
"""

from __future__ import annotations

import json
import logging
import time
import uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger("task_queue")

QUEUE_FILE = Path(__file__).resolve().parent.parent / "data" / "task_queue.json"
DLQ_FILE = Path(__file__).resolve().parent.parent / "data" / "dead_letter_queue.json"


class TaskQueue:
    """Priority-based task queue with dead letter queue."""

    def __init__(self, queue_path: Optional[Path] = None, dlq_path: Optional[Path] = None):
        self.queue_path = queue_path or QUEUE_FILE
        self.dlq_path = dlq_path or DLQ_FILE
        self.queue_path.parent.mkdir(parents=True, exist_ok=True)
        for p in [self.queue_path, self.dlq_path]:
            if not p.is_file():
                self._write(p, [])

    def _read(self, path: Path) -> list[dict]:
        try:
            with open(path) as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return []

    def _write(self, path: Path, data: list[dict]) -> None:
        tmp = path.with_suffix(".tmp")
        with open(tmp, "w") as f:
            json.dump(data, f, indent=2)
        import os
        os.replace(tmp, path)

    def enqueue(
        self,
        agent_name: str,
        event_type: str,
        record: dict,
        priority: int = 5,
        delay_seconds: int = 0,
        max_retries: int = 3,
        depends_on: Optional[list[str]] = None,
    ) -> str:
        """Enqueue a task for an agent with optional dependency tracking."""
        task_id = str(uuid.uuid4())[:8]
        now = datetime.now(timezone.utc)

        task = {
            "id": task_id,
            "agent": agent_name,
            "event_type": event_type,
            "record": record,
            "priority": priority,
            "status": "queued",
            "created_at": now.isoformat(),
            "available_at": (now + timedelta(seconds=delay_seconds)).isoformat(),
            "retry_count": 0,
            "max_retries": max_retries,
            "errors": [],
            "depends_on": depends_on or [],
        }

        queue = self._read(self.queue_path)
        queue.append(task)
        self._write(self.queue_path, queue)

        logger.info("[TaskQueue] Enqueued %s → %s (priority=%d)", task_id, agent_name, priority)
        return task_id

    def dequeue(self, agent_name: str, batch_size: int = 1) -> list[dict]:
        """Dequeue the highest priority available tasks for an agent."""
        queue = self._read(self.queue_path)
        now = datetime.now(timezone.utc).isoformat()

        # Find available tasks for this agent
        available = [
            t for t in queue
            if t["agent"] == agent_name
            and t["status"] == "queued"
            and t["available_at"] <= now
        ]

        # Filter out tasks whose dependencies aren't met
        def deps_satisfied(task):
            for dep_id in task.get("depends_on", []):
                dep_task = next((t for t in queue if t["id"] == dep_id), None)
                if dep_task and dep_task["status"] != "completed":
                    return False
            return True

        available = [t for t in available if deps_satisfied(t)]

        # Sort by priority (lower = higher), then by created_at
        available.sort(key=lambda x: (x["priority"], x["created_at"]))

        selected = available[:batch_size]

        # Mark as running
        remaining = []
        for task in queue:
            if task["id"] in {s["id"] for s in selected}:
                task["status"] = "running"
                task["started_at"] = datetime.now(timezone.utc).isoformat()
                remaining.append(task)
            else:
                remaining.append(task)

        self._write(self.queue_path, remaining)
        return selected

    def complete(self, task_id: str, result: Optional[dict] = None) -> bool:
        """Mark a task as completed."""
        queue = self._read(self.queue_path)
        for task in queue:
            if task["id"] == task_id:
                task["status"] = "completed"
                task["completed_at"] = datetime.now(timezone.utc).isoformat()
                task["result"] = result or {}
                self._write(self.queue_path, queue)
                logger.info("[TaskQueue] Completed %s", task_id)
                return True
        return False

    def fail(self, task_id: str, error: str, auto_retry: bool = True) -> bool:
        """Mark a task as failed. Optionally retry or send to DLQ."""
        queue = self._read(self.queue_path)
        for task in queue:
            if task["id"] == task_id:
                task["retry_count"] += 1
                task["errors"].append({
                    "time": datetime.now(timezone.utc).isoformat(),
                    "error": error,
                })

                if auto_retry and task["retry_count"] < task.get("max_retries", 3):
                    # Re-queue with exponential backoff
                    delay = 2 ** task["retry_count"]
                    task["status"] = "queued"
                    task["available_at"] = (
                        datetime.now(timezone.utc) + timedelta(seconds=delay)
                    ).isoformat()
                    task["priority"] = min(task["priority"] + 1, 10)  # Lower priority on retry
                    self._write(self.queue_path, queue)
                    logger.info("[TaskQueue] Retry %s (attempt %d, delay %ds)",
                                task_id, task["retry_count"], delay)
                else:
                    # Move to dead letter queue
                    task["status"] = "failed"
                    task["failed_at"] = datetime.now(timezone.utc).isoformat()
                    self._write(self.queue_path, queue)
                    self._send_to_dlq(task)
                    logger.info("[TaskQueue] Failed → DLQ: %s (retries: %d)",
                                task_id, task["retry_count"])

                return True
        return False

    def _send_to_dlq(self, task: dict) -> None:
        """Send a failed task to the dead letter queue."""
        dlq = self._read(self.dlq_path)
        task["dlq_at"] = datetime.now(timezone.utc).isoformat()
        dlq.append(task)
        # Keep last 100 in DLQ
        if len(dlq) > 100:
            dlq = dlq[-100:]
        self._write(self.dlq_path, dlq)

    def retry_from_dlq(self, task_id: str) -> bool:
        """Retry a task from the dead letter queue."""
        dlq = self._read(self.dlq_path)
        for i, task in enumerate(dlq):
            if task["id"] == task_id:
                task["status"] = "queued"
                task["retry_count"] = 0
                task["available_at"] = datetime.now(timezone.utc).isoformat()
                task.pop("dlq_at", None)
                # Add back to main queue
                queue = self._read(self.queue_path)
                queue.append(task)
                self._write(self.queue_path, queue)
                # Remove from DLQ
                dlq.pop(i)
                self._write(self.dlq_path, dlq)
                logger.info("[TaskQueue] Retrying from DLQ: %s", task_id)
                return True
        return False

    def pending_count(self, agent_name: Optional[str] = None) -> int:
        """Count pending tasks."""
        queue = self._read(self.queue_path)
        now = datetime.now(timezone.utc).isoformat()
        count = 0
        for t in queue:
            if t["status"] == "queued" and t["available_at"] <= now:
                if agent_name is None or t["agent"] == agent_name:
                    count += 1
        return count

    def get_queue_length(self) -> dict[str, int]:
        """Get queue length per agent."""
        queue = self._read(self.queue_path)
        counts = {}
        for t in queue:
            if t["status"] == "queued":
                counts[t["agent"]] = counts.get(t["agent"], 0) + 1
        return counts

    def get_status(self, task_id: str) -> str:
        """Get the status of a task by ID."""
        queue = self._read(self.queue_path)
        for task in queue:
            if task["id"] == task_id:
                return task["status"]
        # Check DLQ too
        dlq = self._read(self.dlq_path)
        for task in dlq:
            if task["id"] == task_id:
                return "failed"
        return "not_found"

    def cleanup(self, max_age_hours: int = 24) -> int:
        """Remove completed tasks older than max_age."""
        queue = self._read(self.queue_path)
        now = datetime.now(timezone.utc)
        cutoff = (now - timedelta(hours=max_age_hours)).isoformat()
        remaining = [
            t for t in queue
            if t["status"] != "completed" or t.get("completed_at", "") > cutoff
        ]
        removed = len(queue) - len(remaining)
        self._write(self.queue_path, remaining)
        return removed


# Singleton
task_queue = TaskQueue()
