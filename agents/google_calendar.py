"""Google Calendar client for QuickKitAI real-estate agency."""

from __future__ import annotations

import json
import logging
import os
import urllib.error
import urllib.parse
import urllib.request
import ssl
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from typing import Any

logger = logging.getLogger("google_calendar")

GOOGLE_CALENDAR_ID = os.environ.get("GOOGLE_CALENDAR_ID", "primary")
GOOGLE_CREDENTIALS_FILE = os.environ.get("GOOGLE_CREDENTIALS_FILE", "")


@dataclass
class CalendarEvent:
    event_id: str
    summary: str
    start: str
    end: str
    description: str = ""
    location: str = ""
    attendees: list[str] | None = None
    status: str = "confirmed"
    html_link: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_id": self.event_id,
            "summary": self.summary,
            "start": self.start,
            "end": self.end,
            "description": self.description,
            "location": self.location,
            "attendees": self.attendees or [],
            "status": self.status,
            "html_link": self.html_link,
        }


@dataclass
class TimeSlot:
    start: str
    end: str
    duration_minutes: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "start": self.start,
            "end": self.end,
            "duration_minutes": self.duration_minutes,
        }


class GoogleCalendarClient:
    """Client for the Google Calendar API."""

    def __init__(
        self,
        calendar_id: str = GOOGLE_CALENDAR_ID,
        credentials_file: str = GOOGLE_CREDENTIALS_FILE,
        verify_ssl: bool = True,
    ):
        self.calendar_id = calendar_id
        self.credentials_file = credentials_file
        self._service = None
        self._ctx = ssl.create_default_context()
        if not verify_ssl:
            self._ctx.check_hostname = False
            self._ctx.verify_mode = ssl.CERT_NONE
        self._mode = self._detect_mode()

    def _detect_mode(self) -> str:
        if self.credentials_file and os.path.isfile(self.credentials_file):
            return "google_calendar"
        return "dry_run"

    @property
    def configured(self) -> bool:
        return self._mode == "google_calendar"

    @property
    def mode(self) -> str:
        return self._mode

    def _get_service(self):
        if self._service:
            return self._service
        try:
            from google.oauth2.credentials import Credentials
            from googleapiclient.discovery import build
            creds = Credentials.from_authorized_user_file(self.credentials_file)
            self._service = build("calendar", "v3", credentials=creds)
            return self._service
        except Exception as e:
            logger.warning("Could not init Google Calendar service: %s", e)
            return None

    def _dry_run(self, action: str, **kwargs) -> dict[str, Any]:
        logger.info("[Calendar][DRY-RUN] %s payload=%s", action, kwargs)
        return {
            "ok": True,
            "dry_run": True,
            "data": {
                "id": f"dry_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}",
                "action": action,
                **kwargs,
            },
        }

    def health(self) -> dict[str, Any]:
        return {"mode": self._mode, "configured": self.configured, "calendar_id": self.calendar_id}

    def list_events(
        self,
        *,
        days_ahead: int = 7,
        max_results: int = 20,
        query: str | None = None,
    ) -> list[CalendarEvent]:
        if self._mode == "dry_run":
            return self._dry_run_list_events(days_ahead=days_ahead)
        service = self._get_service()
        if not service:
            return []
        try:
            now = datetime.now(timezone.utc).isoformat()
            later = (datetime.now(timezone.utc) + timedelta(days=days_ahead)).isoformat()
            kwargs = {
                "calendarId": self.calendar_id,
                "timeMin": now,
                "timeMax": later,
                "maxResults": max_results,
                "singleEvents": True,
                "orderBy": "startTime",
            }
            if query:
                kwargs["q"] = query
            events_result = service.events().list(**kwargs).execute()
            events = events_result.get("items", [])
            return [
                CalendarEvent(
                    event_id=e.get("id", ""),
                    summary=e.get("summary", ""),
                    start=e.get("start", {}).get("dateTime", e.get("start", {}).get("date", "")),
                    end=e.get("end", {}).get("dateTime", e.get("end", {}).get("date", "")),
                    description=e.get("description", ""),
                    location=e.get("location", ""),
                    attendees=[a.get("email", "") for a in e.get("attendees", [])],
                    status=e.get("status", "confirmed"),
                    html_link=e.get("htmlLink", ""),
                )
                for e in events
            ]
        except Exception as e:
            logger.error("Calendar list events failed: %s", e)
            return []

    def create_event(
        self,
        summary: str,
        start: str,
        end: str,
        *,
        description: str = "",
        location: str = "",
        attendees: list[str] | None = None,
    ) -> dict[str, Any]:
        if self._mode == "dry_run":
            return self._dry_run("create_event", summary=summary, start=start, end=end)
        service = self._get_service()
        if not service:
            return self._dry_run("create_event_no_service", summary=summary, start=start, end=end)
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
            created = service.events().insert(calendarId=self.calendar_id, body=event).execute()
            return {
                "ok": True,
                "event_id": created.get("id", ""),
                "summary": summary,
                "html_link": created.get("htmlLink", ""),
            }
        except Exception as e:
            logger.error("Calendar create event failed: %s", e)
            return {"ok": False, "error": str(e)}

    def find_free_slots(
        self,
        date: str,
        *,
        duration_minutes: int = 30,
        work_start: str = "09:00",
        work_end: str = "18:00",
    ) -> list[TimeSlot]:
        if self._mode == "dry_run":
            return [
                TimeSlot(f"{date}T10:00:00", f"{date}T10:30:00", 30),
                TimeSlot(f"{date}T14:00:00", f"{date}T14:30:00", 30),
            ]
        service = self._get_service()
        if not service:
            return []
        try:
            day_start = datetime.fromisoformat(f"{date}T{work_start}:00+05:30")
            day_end = datetime.fromisoformat(f"{date}T{work_end}:00+05:30")
            events_result = service.events().list(
                calendarId=self.calendar_id,
                timeMin=day_start.isoformat(),
                timeMax=day_end.isoformat(),
                singleEvents=True,
                orderBy="startTime",
            ).execute()
            events = events_result.get("items", [])
            slots = []
            cursor = day_start
            for e in events:
                ev_start = datetime.fromisoformat(e["start"]["dateTime"])
                ev_end = datetime.fromisoformat(e["end"]["dateTime"])
                if ev_start > cursor:
                    free_minutes = (ev_start - cursor).total_seconds() / 60
                    if free_minutes >= duration_minutes:
                        slots.append(TimeSlot(cursor.isoformat(), ev_start.isoformat(), int(free_minutes)))
                cursor = max(cursor, ev_end)
            if cursor < day_end:
                free_minutes = (day_end - cursor).total_seconds() / 60
                if free_minutes >= duration_minutes:
                    slots.append(TimeSlot(cursor.isoformat(), day_end.isoformat(), int(free_minutes)))
            return slots
        except Exception as e:
            logger.error("Calendar find free slots failed: %s", e)
            return []

    def update_event(self, event_id: str, **kwargs) -> dict[str, Any]:
        if self._mode == "dry_run":
            return self._dry_run("update_event", event_id=event_id, **kwargs)
        service = self._get_service()
        if not service:
            return {"ok": False, "error": "no_service"}
        try:
            event = service.events().get(calendarId=self.calendar_id, eventId=event_id).execute()
            event.update(kwargs)
            updated = service.events().update(calendarId=self.calendar_id, eventId=event_id, body=event).execute()
            return {"ok": True, "event_id": updated.get("id", "")}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def cancel_event(self, event_id: str) -> dict[str, Any]:
        if self._mode == "dry_run":
            return self._dry_run("cancel_event", event_id=event_id)
        service = self._get_service()
        if not service:
            return {"ok": False, "error": "no_service"}
        try:
            service.events().delete(calendarId=self.calendar_id, eventId=event_id).execute()
            return {"ok": True, "event_id": event_id}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def _dry_run_list_events(self, *, days_ahead: int = 7) -> list[CalendarEvent]:
        logger.info("[Calendar][DRY-RUN] Would list events %d days ahead", days_ahead)
        return [
            CalendarEvent(
                event_id="dry_sample_1",
                summary="Sample Site Visit: Skyline Towers",
                start=(datetime.now(timezone.utc) + timedelta(days=1)).replace(hour=10, minute=0).isoformat(),
                end=(datetime.now(timezone.utc) + timedelta(days=1)).replace(hour=10, minute=30).isoformat(),
                location="Patrapada, Bhubaneswar",
            ),
        ]
