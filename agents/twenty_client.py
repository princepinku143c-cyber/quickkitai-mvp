#!/usr/bin/env python3
"""
QuickKitAI — Twenty CRM API Client
====================================
Thin wrapper around Twenty CRM REST API. Used by all agents to:
  - Fetch leads, deals, contacts, activities
  - Update record statuses
  - Create notes / activities
  - Search records

Usage:
    from agents.twenty_client import TwentyClient
    client = TwentyClient()
    leads = client.get_leads()
"""

from __future__ import annotations

import json
import logging
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import urllib.request
import urllib.error
import urllib.parse

logger = logging.getLogger("twenty_client")

CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"
TWENTY_CONFIG = CONFIG_DIR / "twenty.yaml"


class TwentyClient:
    """REST API client for Twenty CRM."""

    def __init__(self, config_path: Optional[Path] = None):
        self.config_path = config_path or TWENTY_CONFIG
        self._base_url: str = ""
        self._api_key: str = ""
        self._workspace_id: str = ""
        self._load_config()

        # API endpoints
        self.rest_url = f"{self._base_url}/rest"

    def _load_config(self) -> None:
        """Load config from YAML file."""
        env_base = os.environ.get("TWENTY_BASE_URL", "").strip().rstrip("/")
        env_key = os.environ.get("TWENTY_API_KEY", "").strip()
        if env_base and env_key:
            self._base_url = env_base
            self._api_key = env_key
            self._workspace_id = os.environ.get("TWENTY_WORKSPACE_ID", "").strip()
            return
        if not self.config_path.is_file():
            raise FileNotFoundError(f"Config not found: {self.config_path}")

        content = self.config_path.read_text()
        for line in content.splitlines():
            ls = line.strip()
            if ls.startswith("instance_url:"):
                self._base_url = ls.split(":", 1)[1].strip().strip('"').strip("'")
            elif ls.startswith("api_key:"):
                self._api_key = ls.split(":", 1)[1].strip().strip('"').strip("'")
            elif ls.startswith("workspace_id:"):
                self._workspace_id = ls.split(":", 1)[1].strip().strip('"').strip("'")

        if not self._base_url or not self._api_key or self._api_key.startswith("${") or "..." in self._api_key:
            raise ValueError(
                f"Missing required config in {self.config_path}: "
                f"instance_url={'✓' if self._base_url else '✗'} "
                "api_key=✗ (set TWENTY_API_KEY; secrets are not loaded from source config)"
            )
        if not re.match(r"^https?://[^\s]+$", self._base_url):
            raise ValueError("TWENTY_BASE_URL/instance_url must be an absolute http(s) URL")

    @property
    def headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

    def _request(
        self,
        method: str,
        endpoint: str,
        data: Optional[dict] = None,
        params: Optional[dict] = None,
    ) -> Optional[dict]:
        """Make an HTTP request to the Twenty CRM API."""
        url = f"{self.rest_url}/{endpoint.lstrip('/')}"
        if params:
            qs = "&".join(f"{k}={urllib.parse.quote(str(v))}" for k, v in params.items())
            url = f"{url}?{qs}"

        body = json.dumps(data).encode() if data else None
        req = urllib.request.Request(url, data=body, headers=self.headers, method=method)

        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read().decode()
                return json.loads(raw) if raw else None
        except urllib.error.HTTPError as e:
            logger.error("HTTP %s: %s %s → %s", e.code, method, endpoint, e.read().decode()[:500])
            return None
        except urllib.error.URLError as e:
            logger.error("URL Error: %s %s → %s", method, endpoint, e.reason)
            return None

    # ---- Leads ----
    def get_leads(self, limit: int = 20) -> list[dict]:
        """Fetch recent leads."""
        result = self._request("GET", "leads", params={"limit": limit})
        if result and isinstance(result, dict):
            return result.get("data", result.get("records", []))
        return []

    def get_lead(self, lead_id: str) -> Optional[dict]:
        """Fetch a single lead by ID."""
        return self._request("GET", f"leads/{lead_id}")

    def update_lead(self, lead_id: str, data: dict) -> Optional[dict]:
        """Update a lead's fields."""
        return self._request("PATCH", f"leads/{lead_id}", data=data)

    # ---- Deals / Opportunities ----
    def get_deals(self, limit: int = 20) -> list[dict]:
        """Fetch recent deals."""
        result = self._request("GET", "opportunities", params={"limit": limit})
        if result and isinstance(result, dict):
            return result.get("data", result.get("records", []))
        return []

    def get_deal(self, deal_id: str) -> Optional[dict]:
        """Fetch a single deal by ID."""
        return self._request("GET", f"opportunities/{deal_id}")

    def update_deal(self, deal_id: str, data: dict) -> Optional[dict]:
        """Update a deal's fields."""
        return self._request("PATCH", f"opportunities/{deal_id}", data=data)

    # ---- Contacts ----
    def get_contacts(self, limit: int = 20) -> list[dict]:
        """Fetch recent contacts."""
        result = self._request("GET", "people", params={"limit": limit})
        if result and isinstance(result, dict):
            return result.get("data", result.get("records", []))
        return []

    # ---- Activities ----
    def create_activity(self, activity_type: str, data: dict) -> Optional[dict]:
        """Create a timeline activity (note, email, etc.)."""
        payload = {"type": activity_type, **data}
        return self._request("POST", "activities", data=payload)

    def add_note(self, lead_id: str, content: str) -> Optional[dict]:
        """Add a note to a lead's timeline."""
        return self.create_activity("note", {
            "leadId": lead_id,
            "note": content,
        })

    # ---- Webhook status ----
    def get_webhooks(self) -> list:
        """Get all webhooks."""
        result = self._request("GET", "webhooks")
        if result and isinstance(result, dict):
            return result.get("data", result.get("records", []))
        return []

    def health_check(self) -> bool:
        """Check if Twenty CRM API is reachable."""
        try:
            result = self._request("GET", "leads", params={"limit": 1})
            return result is not None
        except Exception:
            return False


def retry_with_backoff(fn, max_retries: int = 3, base_delay: float = 1.0):
    """Retry a function with exponential backoff."""
    for attempt in range(max_retries):
        try:
            return fn()
        except Exception as e:
            if attempt == max_retries - 1:
                raise
            delay = base_delay * (2 ** attempt)
            logger.warning("Retry %d/%d after %ss: %s", attempt + 1, max_retries, delay, e)
            time.sleep(delay)
    return None