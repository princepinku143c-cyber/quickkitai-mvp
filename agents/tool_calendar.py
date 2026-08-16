#!/usr/bin/env python3
"""
QuickKitAI — Calendar Tool
============================
Manage events via Google Calendar API (or generic iCal).

Usage:
    from agents.tool_calendar import CalendarTool
    cal = CalendarTool()
    cal.create_event(summary="Demo call", start="2026-07-20T10:00:00", end="2026-07-20T10:30:00")
"""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone, timedelta
from typing import Optional

logger = logging.getLogger("tool_calendar")

# Google Calendar config
GOOGLE_CALENDAR_ID = os.environ.get("GOOGLE_CALENDAR_ID", "primary")
GOOGLE_CREDENTIALS_FILE = os.environ.get("GOOGLE_CREDENTIALS_FILE", "")


class CalendarTool:
    """Manage calendar events (Google Calendar or local)."""

    def __init__(self):
        self.calendar_id = GOOGLE_CALENDAR_ID
        self.creds_file = GOOGLE_CREDENTIALS_FILE
        self._service = None
        self._mode = self._detect_mode()

    def _detect_mode(self) -> str:
        if self.creds_file and os.path.isfile(self.creds_file):
            return "google_calendar"
        return "dry_run"

    def _get_service(self):
        """Lazy-init Google Calendar service."""
        if self._service:
            return self._service
        try:
            from google.oauth2.credentials import Credentials
            from googleapiclient.discovery import build
            creds = Credentials.from_authorized_user_file(self.creds_file)
            self._service = build("calendar", "v3", credentials=creds)
            return self._service
        except Exception as e:
            logger.warning("[Calendar] Could not init Google service: %s", e)
            return None

    def create_event(self, summary: str, start: str, end: str,
                     description: str = "", attendees: Optional[list] = None,
                     location: str = "") -> dict:
        """Create a calendar event."""
        if self._mode == "dry_run":
            return self._dry_run("create", summary, start, end)

        service = self._get_service()
        if not service:
            return self._dry_run("create (no service)", summary, start, end)

        try:
            event = {
                "summary": summary,
                "description": description,
                "start": {"dateTime": start, "timeZone": "Asia/Kolkata"},
                "end": {"dateTime": end, "timeZone": "Asia/Kolkata"},
            }
            if location:
                event["location"] = location
            if attendees:
                event["attendees"] = [{"email": a} for a in attendees]

            created = service.events().insert(
                calendarId=self.calendar_id, body=event
            ).execute()

            logger.info("[Calendar] Created event: %s (%s)", summary, created.get("id"))
            return {
                "success": True,
                "event_id": created.get("id"),
                "summary": summary,
                "html_link": created.get("htmlLink", ""),
            }

        except Exception as e:
            logger.error("[Calendar] Failed to create event: %s", e)
            return {"success": False, "error": str(e)}

    def list_events(self, max_results: int = 10,
                    days_ahead: int = 7) -> list[dict]:
        """List upcoming events."""
        if self._mode == "dry_run":
            logger.info("[Calendar][DRY-RUN] Would list events")
            return []

        service = self._get_service()
        if not service:
            return []

        try:
            now = datetime.now(timezone.utc).isoformat()
            later = (datetime.now(timezone.utc) + timedelta(days=days_ahead)).isoformat()

            events_result = service.events().list(
                calendarId=self.calendar_id,
                timeMin=now,
                timeMax=later,
                maxResults=max_results,
                singleEvents=True,
                orderBy="startTime",
            ).execute()

            events = events_result.get("items", [])
            result = []
            for e in events:
                result.append({
                    "id": e.get("id"),
                    "summary": e.get("summary"),
                    "start": e.get("start", {}).get("dateTime", e.get("start", {}).get("date")),
                    "end": e.get("end", {}).get("dateTime", e.get("end", {}).get("date")),
                })
            return result

        except Exception as e:
            logger.error("[Calendar] Failed to list events: %s", e)
            return []

    def find_free_slots(self, date: str, duration_minutes: int = 30,
                        work_start: str = "09:00", work_end: str = "18:00") -> list[dict]:
        """Find free time slots on a given date."""
        if self._mode == "dry_run":
            return [{"start": f"{date}T10:00:00", "end": f"{date}T10:30:00"}]

        # Get existing events
        events = self.list_events(days_ahead=1)
        # Filter to requested date
        day_events = [e for e in events if e.get("start", "").startswith(date)]
        day_events.sort(key=lambda x: x.get("start", ""))

        # Build free slots
        from datetime import datetime
        start_dt = datetime.fromisoformat(f"{date}T{work_start}:00+05:30")
        end_dt = datetime.fromisoformat(f"{date}T{work_end}:00+05:30")

        slots = []
        cursor = start_dt
        for event in day_events:
            ev_start = datetime.fromisoformat(event["start"])
            ev_end = datetime.fromisoformat(event["end"])
            if ev_start > cursor:
                free_minutes = (ev_start - cursor).total_seconds() / 60
                if free_minutes >= duration_minutes:
                    slots.append({
                        "start": cursor.isoformat(),
                        "end": ev_start.isoformat(),
                        "duration_minutes": int(free_minutes),
                    })
            cursor = max(cursor, ev_end)

        # Check after last event
        if cursor < end_dt:
            free_minutes = (end_dt - cursor).total_seconds() / 60
            if free_minutes >= duration_minutes:
                slots.append({
                    "start": cursor.isoformat(),
                    "end": end_dt.isoformat(),
                    "duration_minutes": int(free_minutes),
                })

        return slots

    def _dry_run(self, action: str, summary: str = "", start: str = "", end: str = "") -> dict:
        """Dry-run mode."""
        logger.info("[Calendar][DRY-RUN] Would %s: '%s' (%s → %s)", action, summary, start, end)
        return {
            "success": True,
            "dry_run": True,
            "summary": summary,
            "start": start,
            "end": end,
        }

    def health(self) -> dict:
        """Check calendar tool status."""
        return {
            "mode": self._mode,
            "configured": self._mode != "dry_run",
            "calendar_id": self.calendar_id,
        }


if __name__ == "__main__":
    import sys
    cal = CalendarTool()
    if len(sys.argv) > 3:
        result = cal.create_event(sys.argv[1], sys.argv[2], sys.argv[3])
        print(json.dumps(result, indent=2))
    else:
        print(json.dumps(cal.health(), indent=2))
