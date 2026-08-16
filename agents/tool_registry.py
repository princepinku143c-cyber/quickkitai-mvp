#!/usr/bin/env python3
"""
QuickKitAI — Tool Registry (MCP-style)
=========================================
Unified tool registry that agents use to access:
  - Email (SendGrid/SMTP)
  - WhatsApp (Twilio/WA Business)
  - Calendar (Google Calendar)
  - Memory (Advanced Memory)
  - Web (HTTP requests, scraping)
  - Maps (geocoding, routing)

Acts like an MCP server but direct Python imports — no HTTP overhead.

Usage:
    from agents.tool_registry import tools
    tools.email.send("user@example.com", "Hello", "World")
    tools.whatsapp.send("+911234567890", "Hi!")
    tools.calendar.create_event("Meeting", "2026-07-20T10:00", "2026-07-20T11:00")
    tools.remember("fact_key", fact_value)
    tools.recall("search query")
"""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone
from typing import Any, Optional

import requests

from agents.advanced_memory import AdvancedMemory

logger = logging.getLogger("tool_registry")


class ToolRegistry:
    """Unified tool registry for all agents."""

    def __init__(self):
        self._email = None
        self._whatsapp = None
        self._calendar = None
        self._brain = None

    # ── Lazy-initialized tools ──────────────────────────────────────────

    @property
    def email(self):
        if self._email is None:
            from agents.tool_email import EmailTool
            self._email = EmailTool()
        return self._email

    @property
    def whatsapp(self):
        from agents.tool_whatsapp import WhatsAppTool
        self._whatsapp = WhatsAppTool()
        return self._whatsapp

    @property
    def calendar(self):
        if self._calendar is None:
            from agents.tool_calendar import CalendarTool
            self._calendar = CalendarTool()
        return self._calendar

    @property
    def brain(self):
        if self._brain is None:
            self._brain = AdvancedMemory()
        return self._brain

    # ── High-level tool methods ─────────────────────────────────────────

    def send_email(self, to: str, subject: str, body: str,
                   template: Optional[str] = None,
                   variables: Optional[dict] = None) -> dict:
        """Send an email. Uses template if provided."""
        if template and variables:
            return self.email.send_template(to, template, variables)
        return self.email.send(to, subject, body)

    def send_whatsapp(self, to: str, message: str) -> dict:
        """Send a WhatsApp message."""
        return self.whatsapp.send(to, message)

    def schedule_event(self, summary: str, start: str, end: str,
                       description: str = "", attendees: Optional[list] = None) -> dict:
        """Create a calendar event."""
        return self.calendar.create_event(summary, start, end, description, attendees)

    def list_upcoming(self, days: int = 7) -> list[dict]:
        """List upcoming calendar events."""
        return self.calendar.list_events(days_ahead=days)

    # ── Web tool ────────────────────────────────────────────────────────

    def http_get(self, url: str, headers: Optional[dict] = None,
                 timeout: int = 15) -> dict:
        """Make an HTTP GET request."""
        try:
            resp = requests.get(url, headers=headers or {}, timeout=timeout)
            return {
                "success": True,
                "status_code": resp.status_code,
                "body": resp.text[:5000],
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def http_post(self, url: str, data: Any = None,
                  json_data: Optional[dict] = None,
                  headers: Optional[dict] = None,
                  timeout: int = 15) -> dict:
        """Make an HTTP POST request."""
        try:
            resp = requests.post(
                url, data=data, json=json_data,
                headers=headers or {}, timeout=timeout,
            )
            return {
                "success": True,
                "status_code": resp.status_code,
                "body": resp.text[:5000],
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ── Memory wrappers ─────────────────────────────────────────────────

    def remember(self, key: str, value: Any, category: str = "agent",
                 importance: float = 0.5) -> None:
        """Store a fact in semantic memory."""
        self.brain.learn_fact(key, value, category, importance)

    def recall(self, query: str, limit: int = 10) -> list[dict]:
        """Search across all memory tiers."""
        return self.brain.recall(query, limit)

    def get_knowledge(self, category: Optional[str] = None) -> dict:
        """Get all knowledge facts."""
        return self.brain.get_knowledge(category)

    # ── Health ──────────────────────────────────────────────────────────

    def health(self) -> dict:
        """Get health status of all tools."""
        return {
            "email": self.email.health(),
            "whatsapp": self.whatsapp.health(),
            "calendar": self.calendar.health(),
            "memory": {
                "episodic_cache": len(self.brain.episodic._cache),
                "semantic_facts": len(self.brain.semantic._facts),
                "long_term_memories": len(self.brain.long_term._memories),
            },
        }

    def summary(self) -> dict:
        """Get full registry summary."""
        h = self.health()
        return {
            "tools_available": [k for k, v in h.items() if isinstance(v, dict) and v.get("configured", True)],
            "configured": sum(1 for k, v in h.items()
                              if isinstance(v, dict) and v.get("configured", False)),
            "health": h,
        }


# Singleton
tools = ToolRegistry()


if __name__ == "__main__":
    print(json.dumps(tools.health(), indent=2))
