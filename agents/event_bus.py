#!/usr/bin/env python3
"""
QuickKitAI — Agent-to-Agent Event Bus
========================================
Pub/sub event bus for inter-agent communication.
Agents can:
  - publish(message) → broadcast to all subscribers
  - subscribe(event_type, handler) → receive relevant messages
  - Agents listen for cross-agent events and respond

Usage:
    from agents.event_bus import event_bus

    @event_bus.subscribe("lead.qualified")
    def handle_qualified(data):
        pass  # Intel agent now knows lead is qualified

    event_bus.publish("lead.qualified", {"lead_id": "...", "score": 85})
"""

from __future__ import annotations

import json
import logging
import os
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional

logger = logging.getLogger("event_bus")

EVENT_LOG_FILE = Path(__file__).resolve().parent.parent / "data" / "event_bus_log.json"


class EventBus:
    """Agent-to-agent pub/sub event bus."""

    def __init__(self):
        self._subscribers: dict[str, list[dict]] = defaultdict(list)  # event_type → [{handler, agent_name}]
        self._history: list[dict] = []
        self.log_path = EVENT_LOG_FILE
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        if self.log_path.is_file():
            try:
                with open(self.log_path) as f:
                    self._history = json.load(f)
            except (json.JSONDecodeError, FileNotFoundError):
                self._history = []
        # Keep last 200
        if len(self._history) > 200:
            self._history = self._history[-200:]

    def subscribe(self, agent_name: str, event_type: str, handler: Callable):
        """Subscribe an agent to an event type."""
        if not isinstance(agent_name, str) or not agent_name.strip() or not isinstance(event_type, str) or not event_type.strip():
            raise ValueError("agent_name and event_type must be non-empty strings")
        if not callable(handler):
            raise TypeError("handler must be callable")
        sub = {"agent_name": agent_name, "handler": handler, "subscribed_at": time.time()}
        self._subscribers[event_type].append(sub)
        logger.info("[EventBus] %s subscribed to '%s'", agent_name, event_type)

    def unsubscribe(self, agent_name: str, event_type: str) -> bool:
        """Unsubscribe an agent from an event type."""
        if not isinstance(event_type, str) or not event_type.strip():
            return True
        before = len(self._subscribers.get(event_type, []))
        self._subscribers[event_type] = [
            s for s in self._subscribers[event_type]
            if s["agent_name"] != agent_name
        ]
        return True

    def publish(self, event_type: Optional[str], data: Optional[Union[dict, Any]], source: Optional[str] = "system") -> list[Any]:
        """Publish an event to all subscribers. Returns handler results."""
        results = []
        if event_type is None:
            event_type = ""
        event_type = str(event_type)
        source = str(source or "system")

        if not isinstance(data, dict):
            safe_data: dict = {}
        else:
            safe_data = data

        timestamp = datetime.now(timezone.utc).isoformat()

        # Log event
        entry = {
            "event": event_type,
            "source": source,
            "timestamp": timestamp,
            "summary": {k: v for k, v in safe_data.items() if k != "record"},
        }
        self._history.append(entry)
        # Persist
        try:
            history = self._history[-200:]
            tmp = self.log_path.with_suffix(".tmp")
            with open(tmp, "w") as f:
                json.dump(history, f, indent=2)
            os.replace(tmp, self.log_path)
        except (OSError, TypeError, ValueError):
            pass

        # Notify subscribers
        subscribers = self._subscribers.get(event_type, [])[:]
        logger.info("[EventBus] Publishing '%s' → %d subscriber(s)", event_type, len(subscribers))

        for sub in subscribers:
            try:
                result = sub["handler"](safe_data)
                results.append({"agent": sub["agent_name"], "success": True, "result": str(result)[:200]})
            except Exception as e:
                logger.error("[EventBus] Handler error for %s on '%s': %s",
                             sub["agent_name"], event_type, e)
                results.append({"agent": sub["agent_name"], "success": False, "error": str(e)})

        return results

    def get_subscribers(self, event_type: str) -> list[str]:
        """List agents subscribed to an event type."""
        return [s["agent_name"] for s in self._subscribers.get(event_type, [])]

    def get_all_subscribers(self) -> dict[str, list[str]]:
        """Get all subscriptions."""
        return {k: [s["agent_name"] for s in v] for k, v in self._subscribers.items()}

    def get_recent_events(self, limit: int = 10) -> list[dict]:
        """Get recent event bus activity."""
        return self._history[-limit:]


# Singleton
event_bus = EventBus()
