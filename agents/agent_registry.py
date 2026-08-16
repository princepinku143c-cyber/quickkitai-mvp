#!/usr/bin/env python3
"""
QuickKitAI — Agent Registry
=============================
Central registry of all agents, their capabilities, status, and load.
Allows dynamic agent discovery and capability-based routing.

Usage:
    from agents.agent_registry import agent_registry
    agent_registry.register("sales", "lead.created", handler=..., priority=1)
    agent_registry.register("intel", "deal.stage.updated", handler=...)
    capable = agent_registry.find_agents_for_event("lead.created")
"""

from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional

logger = logging.getLogger("agent_registry")

REGISTRY_FILE = Path(__file__).resolve().parent.parent / "data" / "agent_registry.json"


class AgentRegistry:
    """Registry for agent capabilities and status."""

    def __init__(self, registry_path: Optional[Path] = None):
        self.path = registry_path or REGISTRY_FILE
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.is_file():
            self._save({
                "agents": {},
                "events": {},
                "last_updated": datetime.now(timezone.utc).isoformat(),
            })
        self._agents: dict = {}
        self._load()

    def _load(self) -> None:
        try:
            with open(self.path) as f:
                data = json.load(f)
            self._agents = data.get("agents", {})
        except (json.JSONDecodeError, FileNotFoundError):
            self._agents = {}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self._save()

    def _save(self, data: Optional[dict] = None) -> None:
        if data is None:
            data = {
                "agents": self._agents,
                "last_updated": datetime.now(timezone.utc).isoformat(),
            }
        tmp = self.path.with_suffix(".tmp")
        with open(tmp, "w") as f:
            json.dump(data, f, indent=2)
        import os
        os.replace(tmp, self.path)

    def register(
        self,
        name: str,
        events: list[str],
        description: str = "",
        priority: int = 5,
        max_concurrent: int = 3,
    ) -> None:
        """Register an agent with its capabilities."""
        agent = self._agents.setdefault(name, {
            "name": name,
            "description": description,
            "events": [],
            "priority": priority,
            "status": "idle",
            "load": 0,
            "max_concurrent": max_concurrent,
            "total_tasks": 0,
            "successful_tasks": 0,
            "failed_tasks": 0,
            "avg_duration_ms": 0,
            "last_heartbeat": datetime.now(timezone.utc).isoformat(),
            "registered_at": datetime.now(timezone.utc).isoformat(),
        })

        for event in events:
            if event not in agent["events"]:
                agent["events"].append(event)

        agent["description"] = description or agent["description"]
        agent["priority"] = priority
        agent["max_concurrent"] = max_concurrent
        self._save()
        logger.info("[Registry] Registered agent '%s' for events: %s", name, events)

    def unregister(self, name: str) -> bool:
        """Remove an agent from registry."""
        if name in self._agents:
            del self._agents[name]
            self._save()
            logger.info("[Registry] Unregistered agent '%s'", name)
            return True
        return False

    def heartbeat(self, name: str) -> None:
        """Update agent heartbeat timestamp."""
        if name in self._agents:
            self._agents[name]["last_heartbeat"] = datetime.now(timezone.utc).isoformat()
            self._save()

    def update_status(self, name: str, status: str) -> None:
        """Update agent status (idle, busy, error, offline)."""
        if name in self._agents:
            self._agents[name]["status"] = status
            self._save()

    def record_task_result(self, name: str, success: bool, duration_ms: int) -> None:
        """Record a task result for an agent."""
        if name not in self._agents:
            return
        agent = self._agents[name]
        agent["total_tasks"] += 1
        if success:
            agent["successful_tasks"] += 1
        else:
            agent["failed_tasks"] += 1

        # Running average
        prev_avg = agent["avg_duration_ms"]
        agent["avg_duration_ms"] = (
            (prev_avg * (agent["total_tasks"] - 1) + duration_ms) / agent["total_tasks"]
        )
        agent["load"] = max(0, agent["load"] - 1)
        agent["status"] = "idle" if agent["load"] <= 0 else "busy"
        self._save()

    def increment_load(self, name: str) -> None:
        if name in self._agents:
            self._agents[name]["load"] = self._agents[name].get("load", 0) + 1
            self._agents[name]["status"] = "busy"
            self._save()

    def find_agents_for_event(self, event_type: str) -> list[dict]:
        """Find all agents that can handle a given event type, sorted by priority."""
        capable = []
        for name, info in self._agents.items():
            if event_type in info.get("events", []):
                # Check if agent has capacity
                if info.get("load", 0) < info.get("max_concurrent", 3):
                    capable.append({
                        "name": name,
                        "priority": info.get("priority", 5),
                        "load": info.get("load", 0),
                        "max_concurrent": info.get("max_concurrent", 3),
                        "status": info.get("status", "idle"),
                    })

        # Sort by priority (lower number = higher priority)
        capable.sort(key=lambda x: (x["priority"], x["load"]))
        return capable

    def get_agent(self, name: str) -> Optional[dict]:
        return self._agents.get(name)

    def list_agents(self) -> dict[str, dict]:
        return dict(self._agents)

    def get_healthy_agents(self) -> list[dict]:
        """Return agents that have sent heartbeat in last 60s."""
        now = datetime.now(timezone.utc)
        healthy = []
        for name, info in self._agents.items():
            try:
                hb = datetime.fromisoformat(info["last_heartbeat"])
                if (now - hb).total_seconds() < 60:
                    healthy.append({"name": name, **info})
            except Exception:
                pass
        return healthy

    def summary(self) -> dict:
        """Get registry summary."""
        total = len(self._agents)
        healthy = len(self.get_healthy_agents())
        idle = sum(1 for a in self._agents.values() if a.get("status") == "idle")
        busy = sum(1 for a in self._agents.values() if a.get("status") == "busy")
        total_tasks = sum(a.get("total_tasks", 0) for a in self._agents.values())
        success_rate = (
            sum(a.get("successful_tasks", 0) for a in self._agents.values()) / total_tasks
            if total_tasks > 0 else 0
        )
        return {
            "total_agents": total,
            "healthy": healthy,
            "idle": idle,
            "busy": busy,
            "total_tasks": total_tasks,
            "success_rate": round(success_rate * 100, 1),
        }


# Singleton
agent_registry = AgentRegistry()
