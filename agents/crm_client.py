"""CRM client for QuickKitAI real-estate agency."""

from __future__ import annotations

import json
import logging
import os
import urllib.error
import urllib.parse
import urllib.request
import ssl
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger("crm_client")

CRM_BASE_URL = os.environ.get("TWENTY_BASE_URL", "").rstrip("/")
CRM_API_KEY = os.environ.get("TWENTY_API_KEY", "")
CRM_WORKSPACE_ID = os.environ.get("TWENTY_WORKSPACE_ID", "")

DEFAULTS = {
    "lead": {
        "stage": "NEW",
        "source": "other",
        "status": "OPEN",
        "priority": "MEDIUM",
    },
    "deal": {
        "stage": "LEAD",
        "probability": 10,
    },
}


@dataclass
class LeadInput:
    name: str
    company: str = ""
    email: str = ""
    phone: str = ""
    source: str = "website"
    stage: str = "NEW"
    budget: float = 0
    city: str = ""
    locality: str = ""
    bhk: int = 0
    property_type: str = ""
    timeline: str = ""
    financing: str = ""
    purpose: str = ""
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class CRMClient:
    """Client for the Twenty CRM REST and GraphQL API."""

    def __init__(
        self,
        base_url: str = CRM_BASE_URL,
        api_key: str = CRM_API_KEY,
        workspace_id: str = CRM_WORKSPACE_ID,
        verify_ssl: bool = True,
    ):
        self.base_url = (base_url or "").rstrip("/")
        self.api_key = api_key
        self.workspace_id = workspace_id
        self._ctx = ssl.create_default_context()
        if not verify_ssl:
            self._ctx.check_hostname = False
            self._ctx.verify_mode = ssl.CERT_NONE

    @property
    def configured(self) -> bool:
        return bool(self.base_url and self.api_key)

    @property
    def mode(self) -> str:
        if self.configured:
            return "live"
        return "dry_run"

    def _headers(self) -> dict[str, str]:
        h = {"Accept": "application/json", "Content-Type": "application/json"}
        if self.api_key:
            h["Authorization"] = f"Bearer {self.api_key}"
        return h

    def _request(self, method: str, path: str, payload: dict | None = None) -> dict[str, Any]:
        if not self.configured:
            return self._dry_run(method, path, payload)
        url = f"{self.base_url}{path}"
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode() if payload is not None else None,
            headers=self._headers(),
            method=method,
        )
        try:
            with urllib.request.urlopen(req, timeout=15, context=self._ctx) as r:
                raw = r.read().decode("utf-8", errors="replace")
                return {"ok": True, "status": r.status, "data": json.loads(raw) if raw else {}}
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace") if e.fp else ""
            logger.warning("CRM HTTP %s %s → %s: %s", method, path, e.code, body[:200])
            return {"ok": False, "status": e.code, "error": body[:500]}
        except Exception as e:
            logger.warning("CRM request failed %s %s → %s", method, path, e)
            return {"ok": False, "status": 0, "error": str(e)[:500]}

    def _dry_run(self, method: str, path: str, payload: dict | None) -> dict[str, Any]:
        logger.info("[CRM][DRY-RUN] %s %s payload=%s", method, path, payload)
        return {
            "ok": True,
            "status": 200,
            "dry_run": True,
            "data": {
                "id": f"dry_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}",
                "method": method,
                "path": path,
            },
        }

    def health(self) -> dict[str, Any]:
        return self._request("GET", "/rest/v1/health")

    def me(self) -> dict[str, Any]:
        return self._request("GET", "/rest/auth/me")

    def list_leads(self, limit: int = 10) -> dict[str, Any]:
        return self._request("GET", f"/rest/v1/people?limit={limit}")

    def list_companies(self, limit: int = 10) -> dict[str, Any]:
        return self._request("GET", f"/rest/v1/companies?limit={limit}")

    def list_opportunities(self, limit: int = 10) -> dict[str, Any]:
        return self._request("GET", f"/rest/v1/opportunities?limit={limit}")

    def create_lead(self, lead: LeadInput) -> dict[str, Any]:
        payload = {
            "name": {"firstName": lead.name, "lastName": ""},
            "companyId": lead.company or "",
            "emails": {"primaryEmail": lead.email, "additionalEmails": []},
            "phones": {"primaryPhoneNumber": lead.phone, "additionalPhones": []},
            "source": lead.source,
            "stage": lead.stage,
            "city": lead.city,
            "locality": lead.locality,
            "notes": lead.notes,
        }
        return self._request("POST", "/rest/v1/people", payload)

    def create_company(self, name: str, domain: str = "", industry: str = "") -> dict[str, Any]:
        return self._request("POST", "/rest/v1/companies", {
            "name": name,
            "domainName": domain,
            "industry": industry,
        })

    def create_opportunity(self, title: str, company_id: str = "", stage: str = "LEAD", amount: float = 0) -> dict[str, Any]:
        return self._request("POST", "/rest/v1/opportunities", {
            "name": title,
            "companyId": company_id,
            "stage": stage,
            "amount": amount,
        })

    def update_lead_stage(self, person_id: str, stage: str) -> dict[str, Any]:
        return self._request("PATCH", f"/rest/v1/people/{person_id}", {"stage": stage})

    def add_note(self, person_id: str, body: str) -> dict[str, Any]:
        return self._request("POST", "/rest/v1/notes", {
            "body": body,
            "personId": person_id,
        })

    def search_leads(self, query: str) -> dict[str, Any]:
        if not self.configured:
            return {"ok": True, "dry_run": True, "data": []}
        return self._request("GET", f"/rest/v1/people?filter[name][ilike]=%25{urllib.parse.quote(query)}%25")
