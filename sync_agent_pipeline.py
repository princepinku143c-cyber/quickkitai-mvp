#!/usr/bin/env python3
"""
QuickKitAI ↔ Twenty CRM Sync Agent Pipeline

A cron-based pipeline that:
1. Syncs new leads from QuickKitAI SQLite to Twenty CRM
2. Fetches updated records from Twenty CRM and writes them back to SQLite
3. Checks for upcoming followups (due within 24h) and creates task entries
4. Generates a summary report

Usage:
  python3 sync_agent_pipeline.py              # Run full sync
  python3 sync_agent_pipeline.py --dry-run    # Print what would happen
  python3 sync_agent_pipeline.py --quiet      # Only output report JSON

Dependencies: Python 3 stdlib only (sqlite3, urllib, json, datetime)
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

# ── Configuration ──────────────────────────────────────────────────────────

ROOT = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("QUICKKITAI_DB", str(ROOT / "quickkitai.db")))
CONFIG_DIR = ROOT / "config"
MIGRATION_MAP_PATH = CONFIG_DIR / "twenty_migration_map.json"
TWENTY_YAML_PATH = CONFIG_DIR / "twenty.yaml"

# Twenty CRM connection (from config file or env overrides)
TWENTY_BASE_URL = os.environ.get(
    "TWENTY_BASE_URL",
    "https://twenty-mrsx.srv1836609.hstgr.cloud",
)
TWENTY_API_KEY = os.environ.get(
    "TWENTY_API_KEY",
    "eyJhbGciOiJFUzI1NiIsInR5cCI6IkpXVCIsImtpZCI6ImE0ODcxYzJjLTE3ODUtNGJlZi05ODAyLTQ3NDg4YTU3NWY3ZCJ9"
    ".eyJzdWIiOiI2ZDAzOWI5Yy1kNDNkLTQ0MWQtODJiYy05MDM0MjU3NmI5MGMiLCJ0eXBlIjoiQVBJX0tFWSIsIndvcmtzcGFjZUlkIjoiNmQwMzliOWMtZDQzZC00NDFkLTgyYmMtOTAzNDI1NzZiOTBjIiwiaWF0IjoxNzg0NDMwNTk1LCJleHAiOjQ5MzgwMzA1OTQsImp0aSI6IjdkY2QzNDQ0LWNlZWItNGJkYS1hN2MzLTk1Y2E5MzU0ZGI1ZCJ9"
    ".nxaNe6hhMaAPlrKS4jI1tknEcclAUA41pm9pT8MXnJR_aqgz6mC4EClijhEYlPTC_uhqH3oNGeKmkSXoOjdDvw",
)
TWENTY_WORKSPACE_ID = os.environ.get(
    "TWENTY_WORKSPACE_ID",
    "6d039b9c-d43d-441d-82bc-90342576b90c",
)

PIPELINE_VERSION = "1.0.0"


# ── Helpers ────────────────────────────────────────────────────────────────

def _now() -> str:
    """ISO-8601 timestamp in UTC."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _parse_dt(s: str) -> datetime | None:
    """Parse ISO datetime string to naive UTC datetime."""
    if not s:
        return None
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            return dt
        return dt.astimezone(timezone.utc).replace(tzinfo=None)
    except (ValueError, TypeError):
        return None


def _db_connect() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _init_sync_mapping_table() -> None:
    """Create the sync_mapping table if it doesn't exist."""
    with _db_connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS sync_mapping (
                mapping_id INTEGER PRIMARY KEY AUTOINCREMENT,
                quickkitai_type TEXT NOT NULL,
                quickkitai_id INTEGER NOT NULL,
                twenty_type TEXT NOT NULL,
                twenty_id TEXT NOT NULL,
                last_synced_at TEXT NOT NULL,
                sync_status TEXT NOT NULL DEFAULT 'active',
                UNIQUE(quickkitai_type, quickkitai_id, twenty_type, twenty_id)
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_sync_mapping_qq
            ON sync_mapping(quickkitai_type, quickkitai_id)
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_sync_mapping_twenty
            ON sync_mapping(twenty_type, twenty_id)
            """
        )
        conn.commit()


def _get_auth_header() -> dict[str, str]:
    return {
        "Authorization": f"Bearer {TWENTY_API_KEY}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


def _twenty_request(
    method: str,
    endpoint: str,
    body: dict | None = None,
    params: dict[str, str] | None = None,
) -> dict | list | None:
    """Make a request to Twenty CRM REST API."""
    url = f"{TWENTY_BASE_URL.rstrip('/')}{endpoint}"
    if params:
        qs = "&".join(f"{k}={v}" for k, v in params.items())
        url = f"{url}?{qs}"

    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")

    req = Request(url, data=data, method=method, headers=_get_auth_header())

    try:
        with urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8")
            if not raw:
                return None
            return json.loads(raw)
    except HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")[:500]
        print(f"  ⚠ HTTP {e.code} on {method} {endpoint}: {err_body}", file=sys.stderr)
        return None
    except URLError as e:
        print(f"  ⚠ Network error on {method} {endpoint}: {e.reason}", file=sys.stderr)
        return None
    except Exception as e:
        print(f"  ⚠ Unexpected error on {method} {endpoint}: {e}", file=sys.stderr)
        return None


def _twenty_get_all(endpoint: str, limit: int = 100) -> list[dict]:
    """Paginate through a Twenty CRM list endpoint."""
    all_records: list[dict] = []
    cursor: str | None = None
    while True:
        params: dict[str, str] = {"limit": str(limit)}
        if cursor:
            params["startingAfter"] = cursor
        result = _twenty_request("GET", endpoint, params=params)
        if not result:
            break
        # Twenty wraps data under result['data'][object_name]
        data = result.get("data", {})
        records = None
        for key in ("people", "companies", "opportunities", "timelineActivities"):
            if key in data:
                records = data[key]
                break
        if records is None:
            break
        all_records.extend(records)
        page_info = result.get("pageInfo", {})
        if not page_info.get("hasNextPage"):
            break
        cursor = page_info.get("endCursor")
    return all_records


def _twenty_create(endpoint: str, body: dict) -> dict | None:
    """Create a record in Twenty CRM."""
    result = _twenty_request("POST", endpoint, body=body)
    if result and "data" in result:
        data = result["data"]
        for key in ("createPerson", "createCompany", "createOpportunity"):
            if key in data:
                return data[key]
        # Some endpoints return the object directly
        for key in ("person", "company", "opportunity"):
            if key in data:
                return data[key]
        return data
    return result


def _twenty_update(endpoint: str, twenty_id: str, body: dict) -> dict | None:
    """Update a record in Twenty CRM."""
    full_endpoint = f"{endpoint}/{twenty_id}"
    result = _twenty_request("PATCH", full_endpoint, body=body)
    return result


# ── Sync Mapping ──────────────────────────────────────────────────────────

def _get_sync_mappings(
    quickkitai_type: str,
    quickkitai_id: int,
) -> list[dict]:
    """Get all Twenty mappings for a QuickKitAI record."""
    with _db_connect() as conn:
        rows = conn.execute(
            """
            SELECT * FROM sync_mapping
            WHERE quickkitai_type = ? AND quickkitai_id = ?
            """,
            (quickkitai_type, quickkitai_id),
        ).fetchall()
    return [dict(r) for r in rows]


def _get_twenty_mapping(
    quickkitai_type: str,
    quickkitai_id: int,
    twenty_type: str,
) -> dict | None:
    """Get a specific mapping."""
    with _db_connect() as conn:
        row = conn.execute(
            """
            SELECT * FROM sync_mapping
            WHERE quickkitai_type = ? AND quickkitai_id = ?
            AND twenty_type = ?
            """,
            (quickkitai_type, quickkitai_id, twenty_type),
        ).fetchone()
    return dict(row) if row else None


def _save_mapping(
    quickkitai_type: str,
    quickkitai_id: int,
    twenty_type: str,
    twenty_id: str,
) -> None:
    """Save or update sync mapping."""
    ts = _now()
    with _db_connect() as conn:
        conn.execute(
            """
            INSERT INTO sync_mapping
                (quickkitai_type, quickkitai_id, twenty_type, twenty_id, last_synced_at, sync_status)
            VALUES (?, ?, ?, ?, ?, 'active')
            ON CONFLICT(quickkitai_type, quickkitai_id, twenty_type, twenty_id)
            DO UPDATE SET last_synced_at = ?, sync_status = 'active'
            """,
            (quickkitai_type, quickkitai_id, twenty_type, twenty_id, ts, ts),
        )
        conn.commit()


def _get_last_sync_time() -> str | None:
    """Get the last time the full pipeline ran."""
    with _db_connect() as conn:
        row = conn.execute(
            """
            SELECT MAX(last_synced_at) as last_sync
            FROM sync_mapping
            """
        ).fetchone()
    return row["last_sync"] if row and row["last_sync"] else None


# ── Data Transform Helpers ───────────────────────────────────────────────

def _split_name(full_name: str) -> dict[str, str]:
    """Split 'John Smith' into {firstName, lastName}."""
    if not full_name:
        return {"firstName": "Unknown", "lastName": "Lead"}
    parts = full_name.strip().split(None, 1)
    first = parts[0] if parts else "Unknown"
    last = parts[1] if len(parts) > 1 else ""
    return {"firstName": first, "lastName": last}


def _wrap_primary_email(email: str | None) -> dict:
    """Wrap email into Twenty's format."""
    return {
        "primaryEmail": email or "",
        "additionalEmails": [],
    }


def _wrap_primary_phone(phone: str | None) -> dict:
    """Wrap phone into Twenty's phones format."""
    return {
        "primaryPhoneNumber": phone or "",
        "primaryPhoneCountryCode": "",
        "primaryPhoneCallingCode": "",
        "additionalPhones": [],
    }


def _wrap_link(url: str | None) -> dict:
    """Wrap URL into Twenty's link format."""
    return {
        "primaryLinkLabel": "",
        "primaryLinkUrl": url or "",
        "secondaryLinks": [],
    }


def _domain_from_company(company_name: str | None) -> dict:
    """Derive domain name from company name."""
    if not company_name:
        return {"primaryLinkLabel": "", "primaryLinkUrl": "", "secondaryLinks": []}
    slug = company_name.strip().lower().replace(" ", "").replace(".", "")
    return {
        "primaryLinkLabel": "",
        "primaryLinkUrl": f"https://{slug}.com",
        "secondaryLinks": [],
    }


def _wrap_amount_micros(value: float | None) -> dict:
    """Convert dollar amount to micros."""
    if value is None:
        return {"amountMicros": None, "currencyCode": "USD"}
    micros = int(value * 1_000_000)
    return {"amountMicros": micros, "currencyCode": "USD"}


def _unpack_amount_micros(amount: dict | None) -> float | None:
    """Convert Twenty amount micros back to dollars."""
    if not amount or not amount.get("amountMicros"):
        return None
    return amount["amountMicros"] / 1_000_000


def _map_stage(stage: str | None) -> str:
    """Map QuickKitAI stage to Twenty stage."""
    mapping = {
        "new": "NEW",
        "contacted": "SCREENING",
        "qualified": "SCREENING",
        "proposal": "MEETING",
        "negotiation": "PROPOSAL",
        "closed_won": "WON",
        "closed_lost": "LOST",
    }
    return mapping.get((stage or "").lower(), "NEW")


def _unmap_stage(twenty_stage: str | None) -> str:
    """Map Twenty stage back to QuickKitAI stage."""
    mapping = {
        "NEW": "new",
        "SCREENING": "contacted",
        "MEETING": "qualified",
        "PROPOSAL": "proposal",
        "WON": "closed_won",
        "LOST": "closed_lost",
    }
    return mapping.get((twenty_stage or "").upper(), "new")


# ── Pipeline Steps ────────────────────────────────────────────────────────

class SyncReport:
    """Accumulates stats across all pipeline steps."""

    def __init__(self):
        self.started_at = _now()
        self.steps: list[dict] = []
        self.errors: list[str] = []
        self.stats: dict = {
            "leads_to_twenty": {"created": 0, "updated": 0, "skipped": 0},
            "leads_from_twenty": {"fetched": 0, "updated_local": 0, "skipped": 0},
            "deals_to_twenty": {"created": 0, "updated": 0, "skipped": 0},
            "deals_from_twenty": {"fetched": 0, "updated_local": 0},
            "followups_due": {"found": 0, "tasks_created": 0},
        }

    def add_step(self, name: str, success: bool, detail: str) -> None:
        self.steps.append({
            "step": name,
            "success": success,
            "detail": detail,
            "timestamp": _now(),
        })

    def add_error(self, msg: str) -> None:
        self.errors.append(msg)

    def to_dict(self) -> dict:
        duration = None
        try:
            start = _parse_dt(self.started_at)
            end = _parse_dt(_now())
            if start and end:
                duration = (end - start).total_seconds()
        except Exception:
            pass
        return {
            "pipeline_version": PIPELINE_VERSION,
            "started_at": self.started_at,
            "completed_at": _now(),
            "duration_seconds": duration,
            "success": len(self.errors) == 0 and all(s["success"] for s in self.steps),
            "steps": self.steps,
            "stats": self.stats,
            "errors": self.errors,
        }


def step_1_sync_leads_to_twenty(report: SyncReport, dry_run: bool) -> None:
    """
    Step 1: Sync new leads from QuickKitAI to Twenty CRM.
    Creates people and companies in Twenty for unmatched leads.
    """
    with _db_connect() as conn:
        leads = conn.execute(
            "SELECT * FROM leads ORDER BY lead_id ASC"
        ).fetchall()

    created = 0
    updated = 0
    skipped = 0

    for lead_row in leads:
        lead = dict(lead_row)
        lead_id = lead["lead_id"]
        lead_name = lead.get("name", "")
        lead_email = lead.get("email", "")
        lead_company = lead.get("company", "")
        lead_stage = lead.get("stage", "new")

        try:
            # ── Check existing mappings ──
            person_map = _get_twenty_mapping("lead", lead_id, "person")
            company_map = _get_twenty_mapping("lead", lead_id, "company")

            needs_person = person_map is None
            needs_company = company_map is None

            if not needs_person and not needs_company:
                skipped += 1
                continue

            if dry_run:
                if needs_person:
                    print(f"  [DRY-RUN] Would create person for lead {lead_id}: {lead_name}")
                if needs_company:
                    print(f"  [DRY-RUN] Would create company for lead {lead_id}: {lead_company}")
                skipped += 1
                report.stats["leads_to_twenty"]["skipped"] = skipped
                continue

            # ── Create Company (if needed) ──
            if needs_company and lead_company:
                company_body = {
                    "name": lead_company,
                    "domainName": _domain_from_company(lead_company),
                }
                company_result = _twenty_create("/rest/companies", company_body)
                if company_result and company_result.get("id"):
                    twenty_company_id = company_result["id"]
                    _save_mapping("lead", lead_id, "company", twenty_company_id)
                    print(f"  ✓ Created Twenty company '{lead_company}' -> {twenty_company_id}")
                    created += 1
                else:
                    print(f"  ⚠ Failed to create company for lead {lead_id}", file=sys.stderr)
                    # Continue anyway — person can exist without company

            # Get the company ID from mapping (may have been just created or existed)
            company_map = _get_twenty_mapping("lead", lead_id, "company")
            twenty_company_id = company_map["twenty_id"] if company_map else None

            # ── Create Person ──
            person_name = _split_name(lead_name)
            person_body: dict = {
                "name": person_name,
                "emails": _wrap_primary_email(lead_email),
                "phones": _wrap_primary_phone(lead.get("phone")),
                "linkedinLink": _wrap_link(lead.get("linkedin_url")),
                "jobTitle": lead.get("niche") or "",
            }
            if twenty_company_id:
                person_body["companyId"] = twenty_company_id

            person_result = _twenty_create("/rest/people", person_body)
            if person_result and person_result.get("id"):
                twenty_person_id = person_result["id"]
                _save_mapping("lead", lead_id, "person", twenty_person_id)
                print(f"  ✓ Created Twenty person '{lead_name}' -> {twenty_person_id}")
                created += 1
            else:
                print(f"  ⚠ Failed to create person for lead {lead_id}", file=sys.stderr)
                continue

            # ── Create Opportunity (if deal exists) ──
            deal_row = conn.execute(
                "SELECT * FROM deals WHERE lead_id = ? LIMIT 1", (lead_id,)
            ).fetchone()
            if deal_row:
                _sync_deal_to_opportunity(dict(deal_row), dry_run, report)

        except Exception as e:
            msg = f"Step 1 error on lead {lead_id}: {e}"
            print(f"  ⚠ {msg}", file=sys.stderr)
            report.add_error(msg)

    report.stats["leads_to_twenty"]["created"] = created
    report.stats["leads_to_twenty"]["updated"] = updated
    report.stats["leads_to_twenty"]["skipped"] = skipped
    report.add_step(
        "sync_leads_to_twenty",
        True,
        f"Created {created} person/company records, updated {updated}, skipped {skipped}",
    )


def _sync_deal_to_opportunity(
    deal: dict, dry_run: bool, report: SyncReport
) -> None:
    """Sync a single QuickKitAI deal to Twenty CRM opportunity."""
    deal_id = deal["deal_id"]
    lead_id = deal["lead_id"]
    deal_value = deal.get("value", 0)

    # Find the person mapping
    person_map = _get_twenty_mapping("lead", lead_id, "person")
    if not person_map:
        return

    opp_map = _get_twenty_mapping("deal", deal_id, "opportunity")

    # Get lead name for deal naming
    with _db_connect() as conn:
        lead_row = conn.execute(
            "SELECT name FROM leads WHERE lead_id = ?", (lead_id,)
        ).fetchone()
    lead_name = lead_row["name"] if lead_row else f"Lead #{lead_id}"

    deal_name = f"Deal - {lead_name}"
    opportunity_body: dict = {
        "name": deal_name,
        "amount": _wrap_amount_micros(deal_value),
        "stage": _map_stage(deal.get("pipeline_stage")),
        "companyId": person_map["twenty_id"],
        "pointOfContactId": person_map["twenty_id"],
    }

    if deal.get("expected_close_date"):
        opportunity_body["closeDate"] = deal["expected_close_date"]

    if dry_run:
        print(f"  [DRY-RUN] Would create/update opportunity for deal {deal_id}")
        return

    if opp_map:
        # Update existing opportunity
        result = _twenty_update(
            "/rest/opportunities", opp_map["twenty_id"], opportunity_body
        )
        if result:
            print(f"  ✓ Updated Twenty opportunity '{deal_name}' -> {opp_map['twenty_id']}")
            report.stats["deals_to_twenty"]["updated"] += 1
    else:
        # Create new opportunity
        result = _twenty_create("/rest/opportunities", opportunity_body)
        if result and result.get("id"):
            opp_id = result["id"]
            _save_mapping("deal", deal_id, "opportunity", opp_id)
            print(f"  ✓ Created Twenty opportunity '{deal_name}' -> {opp_id}")
            report.stats["deals_to_twenty"]["created"] += 1


def step_2_fetch_from_twenty(report: SyncReport, dry_run: bool) -> None:
    """
    Step 2: Fetch updated records from Twenty CRM back to QuickKitAI SQLite.
    Updates lead stages, company names, and deal info.
    """
    # ── Fetch people from Twenty ──
    print("  Fetching people from Twenty CRM...")
    people = _twenty_get_all("/rest/people")
    report.stats["leads_from_twenty"]["fetched"] = len(people)

    updated_local = 0
    skipped = 0

    if dry_run:
        print(f"  [DRY-RUN] Would process {len(people)} people from Twenty CRM")
        report.stats["leads_from_twenty"]["skipped"] = len(people)
        report.add_step(
            "fetch_from_twenty",
            True,
            f"Dry-run: fetched {len(people)} people, would update local leads",
        )
        return

    for person in people:
        try:
            twenty_id = person.get("id")
            if not twenty_id:
                continue

            # Find matching QuickKitAI lead via mapping
            with _db_connect() as conn:
                mapping = conn.execute(
                    """
                    SELECT * FROM sync_mapping
                    WHERE twenty_type = 'person' AND twenty_id = ?
                    """,
                    (twenty_id,),
                ).fetchone()

            if not mapping:
                skipped += 1
                continue

            lead_id = mapping["quickkitai_id"]

            # Extract person data
            person_name = person.get("name", {})
            first_name = person_name.get("firstName", "")
            last_name = person_name.get("lastName", "")
            full_name = f"{first_name} {last_name}".strip() or None

            emails = person.get("emails", {})
            email = emails.get("primaryEmail", "")

            phones = person.get("phones", {})
            phone = phones.get("primaryPhoneNumber", "")

            linkedin = person.get("linkedinLink", {})
            linkedin_url = linkedin.get("primaryLinkUrl", "")

            job_title = person.get("jobTitle", "")

            # Check if anything changed
            with _db_connect() as conn:
                current = conn.execute(
                    "SELECT name, email, phone, linkedin_url, niche, updated_at FROM leads WHERE lead_id = ?",
                    (lead_id,),
                ).fetchone()

            if current:
                changes = {}
                if full_name and full_name != (current["name"] or ""):
                    changes["name"] = full_name
                if email and email != (current["email"] or ""):
                    changes["email"] = email
                if phone and phone != (current["phone"] or ""):
                    changes["phone"] = phone
                if linkedin_url and linkedin_url != (current["linkedin_url"] or ""):
                    changes["linkedin_url"] = linkedin_url
                if job_title and job_title != (current["niche"] or ""):
                    changes["niche"] = job_title

                if changes:
                    changes["updated_at"] = _now()
                    set_clause = ", ".join(f"{k} = ?" for k in changes)
                    values = list(changes.values()) + [lead_id]

                    conn.execute(
                        f"UPDATE leads SET {set_clause} WHERE lead_id = ?",
                        values,
                    )
                    conn.commit()
                    updated_local += 1
                    print(f"  ✓ Updated local lead {lead_id} from Twenty: {list(changes.keys())}")

        except Exception as e:
            report.add_error(f"Step 2 error processing person {person.get('id')}: {e}")

    report.stats["leads_from_twenty"]["updated_local"] = updated_local
    report.stats["leads_from_twenty"]["skipped"] = skipped
    report.add_step(
        "fetch_from_twenty",
        True,
        f"Fetched {len(people)} people, updated {updated_local} local leads, skipped {skipped} unmapped",
    )

    # ── Fetch opportunities from Twenty ──
    print("  Fetching opportunities from Twenty CRM...")
    opportunities = _twenty_get_all("/rest/opportunities")
    report.stats["deals_from_twenty"]["fetched"] = len(opportunities)

    opp_updated = 0
    for opp in opportunities:
        try:
            twenty_id = opp.get("id")
            if not twenty_id:
                continue

            with _db_connect() as conn:
                mapping = conn.execute(
                    """
                    SELECT * FROM sync_mapping
                    WHERE twenty_type = 'opportunity' AND twenty_id = ?
                    """,
                    (twenty_id,),
                ).fetchone()

            if not mapping:
                continue

            deal_id = mapping["quickkitai_id"]

            # Extract opportunity data
            opp_name = opp.get("name")
            opp_amount = _unpack_amount_micros(opp.get("amount"))
            opp_stage = _unmap_stage(opp.get("stage"))
            opp_close_date = opp.get("closeDate")

            with _db_connect() as conn:
                changes = {}
                current = conn.execute(
                    "SELECT * FROM deals WHERE deal_id = ?",
                    (deal_id,),
                ).fetchone()

                if current:
                    if opp_stage and opp_stage != current.get("pipeline_stage", ""):
                        changes["pipeline_stage"] = opp_stage
                    if opp_amount is not None and opp_amount != current.get("value", 0):
                        changes["value"] = opp_amount
                    if opp_close_date and opp_close_date != (current.get("expected_close_date") or ""):
                        changes["expected_close_date"] = opp_close_date

                    if changes:
                        changes["updated_at"] = _now()
                        set_clause = ", ".join(f"{k} = ?" for k in changes)
                        values = list(changes.values()) + [deal_id]
                        conn.execute(
                            f"UPDATE deals SET {set_clause} WHERE deal_id = ?",
                            values,
                        )
                        conn.commit()
                        opp_updated += 1
                        print(f"  ✓ Updated local deal {deal_id} from Twenty opp: {list(changes.keys())}")

        except Exception as e:
            report.add_error(f"Step 2 error processing opportunity {opp.get('id')}: {e}")

    report.stats["deals_from_twenty"]["updated_local"] = opp_updated
    report.add_step(
        "sync_opportunities_from_twenty",
        True,
        f"Fetched {len(opportunities)} opportunities, updated {opp_updated} local deals",
    )


def step_3_check_followups(report: SyncReport, dry_run: bool) -> None:
    """
    Step 3: Check for upcoming followups due within 24 hours.
    Creates task entries in agent_logs and sync_mapping as "tasks".
    """
    now_utc = datetime.now(timezone.utc)
    window_end = now_utc + timedelta(hours=24)

    with _db_connect() as conn:
        followups = conn.execute(
            """
            SELECT f.*, l.name as lead_name, l.company as lead_company
            FROM followups f
            JOIN leads l ON l.lead_id = f.lead_id
            WHERE f.status = 'open'
            ORDER BY f.due_at ASC
            """
        ).fetchall()

    due_followups = []
    for f_row in followups:
        f = dict(f_row)
        due_dt = _parse_dt(f.get("due_at", ""))
        if due_dt and now_utc.replace(tzinfo=None) <= due_dt <= window_end.replace(tzinfo=None):
            due_followups.append(f)

    report.stats["followups_due"]["found"] = len(due_followups)

    if dry_run:
        print(f"  [DRY-RUN] Would create tasks for {len(due_followups)} upcoming followups:")
        for f in due_followups:
            print(f"    - Followup #{f['followup_id']}: {f.get('lead_name', 'Unknown')} due {f['due_at']}")
        report.add_step(
            "check_followups",
            True,
            f"Dry-run: found {len(due_followups)} followups due within 24h",
        )
        return

    tasks_created = 0
    for f in due_followups:
        try:
            lead_name = f.get("lead_name", "Unknown")
            lead_company = f.get("lead_company", "")
            followup_id = f["followup_id"]
            due_at = f.get("due_at", "")
            channel = f.get("channel", "email")

            task_title = f"Follow-up with {lead_name}"
            task_detail = (
                f"Follow-up #{followup_id} for {lead_name}"
                f"{' at ' + lead_company if lead_company else ''}"
                f" via {channel}, due at {due_at}"
            )

            # Create task entry in agent_logs
            conn.execute(
                """
                INSERT INTO agent_logs (agent_name, action, target_id, status, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    "crm_sync",
                    "followup_reminder",
                    str(followup_id),
                    "pending",
                    _now(),
                ),
            )

            # Also log as an activity for the lead
            conn.execute(
                """
                INSERT INTO activities (lead_id, actor, activity_type, channel, message, outcome, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    f["lead_id"],
                    "crm_sync",
                    "followup_reminder",
                    channel,
                    task_detail,
                    "pending",
                    _now(),
                ),
            )

            conn.commit()
            tasks_created += 1
            print(f"  ✓ Created task for followup #{followup_id}: {task_title} due {due_at}")

        except Exception as e:
            report.add_error(f"Step 3 error creating task for followup {f.get('followup_id')}: {e}")

    report.stats["followups_due"]["tasks_created"] = tasks_created
    report.add_step(
        "check_followups",
        True,
        f"Found {len(due_followups)} followups due within 24h, created {tasks_created} task entries",
    )


def step_4_generate_report(report: SyncReport) -> str:
    """
    Step 4: Generate summary report.
    """
    r = report.to_dict()
    success = r["success"]
    status_str = "✅ SUCCESS" if success else "⚠️  COMPLETED WITH ERRORS"
    duration = r.get("duration_seconds", 0)

    lines = [
        "=" * 72,
        f"  QuickKitAI ↔ Twenty CRM Sync Report",
        f"  Pipeline v{r['pipeline_version']}  |  {r['started_at']}",
        "=" * 72,
        f"  Status: {status_str}",
        f"  Duration: {duration:.1f}s" if duration else "",
        "",
        "  ── Leads → Twenty CRM ──",
        f"    Created:     {r['stats']['leads_to_twenty']['created']}",
        f"    Updated:     {r['stats']['leads_to_twenty']['updated']}",
        f"    Skipped:     {r['stats']['leads_to_twenty']['skipped']}",
        "",
        "  ── Twenty CRM → Leads ──",
        f"    Fetched:     {r['stats']['leads_from_twenty']['fetched']}",
        f"    Updated:     {r['stats']['leads_from_twenty']['updated_local']}",
        f"    Unmapped:    {r['stats']['leads_from_twenty']['skipped']}",
        "",
        "  ── Deals → Opportunities ──",
        f"    Created:     {r['stats']['deals_to_twenty']['created']}",
        f"    Updated:     {r['stats']['deals_to_twenty']['updated']}",
        f"    Skipped:     {r['stats']['deals_to_twenty']['skipped']}",
        "",
        "  ── Deals ← Opportunities ──",
        f"    Fetched:     {r['stats']['deals_from_twenty']['fetched']}",
        f"    Updated:     {r['stats']['deals_from_twenty']['updated_local']}",
        "",
        "  ── Followups Due (24h) ──",
        f"    Found:       {r['stats']['followups_due']['found']}",
        f"    Tasks:       {r['stats']['followups_due']['tasks_created']}",
        "",
    ]

    if r["errors"]:
        lines.append("  ── Errors ──")
        for err in r["errors"]:
            lines.append(f"    ⚠ {err}")
        lines.append("")

    lines.append("  ── Steps ──")
    for s in r["steps"]:
        icon = "✓" if s["success"] else "✗"
        lines.append(f"    {icon} {s['step']}: {s['detail']}")

    lines.append("")
    lines.append("=" * 72)
    report_text = "\n".join(lines)

    # Save report to file
    report_dir = ROOT / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    report_file = report_dir / f"sync_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    report_file.write_text(json.dumps(r, indent=2, default=str))

    return report_text


# ── Main Entry Point ──────────────────────────────────────────────────────

def main() -> int:
    """Run the full sync pipeline. Returns exit code (0 = success)."""
    dry_run = "--dry-run" in sys.argv or "--dryrun" in sys.argv
    quiet = "--quiet" in sys.argv
    single_step = None
    for arg in sys.argv:
        if arg.startswith("--step="):
            single_step = arg.split("=", 1)[1]

    if not quiet:
        print(f"\n🔁 QuickKitAI ↔ Twenty CRM Sync Pipeline v{PIPELINE_VERSION}")
        print(f"   Started: {_now()}")
        print(f"   Database: {DB_PATH}")
        print(f"   Twenty:   {TWENTY_BASE_URL}")
        if dry_run:
            print("   🏁 DRY RUN MODE — no changes will be made\n")

    # Initialize
    _init_sync_mapping_table()

    report = SyncReport()

    # Run pipeline steps
    steps = []
    if single_step == "1":
        steps = [("sync_leads_to_twenty", lambda: step_1_sync_leads_to_twenty(report, dry_run))]
    elif single_step == "2":
        steps = [("fetch_from_twenty", lambda: step_2_fetch_from_twenty(report, dry_run))]
    elif single_step == "3":
        steps = [("check_followups", lambda: step_3_check_followups(report, dry_run))]
    else:
        steps = [
            ("sync_leads_to_twenty", lambda: step_1_sync_leads_to_twenty(report, dry_run)),
            ("fetch_from_twenty", lambda: step_2_fetch_from_twenty(report, dry_run)),
            ("check_followups", lambda: step_3_check_followups(report, dry_run)),
        ]

    for step_name, step_fn in steps:
        if not quiet:
            print(f"\n── Step: {step_name} ──")
        try:
            step_fn()
        except Exception as e:
            msg = f"Fatal error in step '{step_name}': {e}"
            print(f"  ⚠ {msg}", file=sys.stderr)
            report.add_error(msg)
            import traceback
            traceback.print_exc()

    # Generate report
    report_text = step_4_generate_report(report)
    print(f"\n{report_text}")

    r = report.to_dict()

    if not quiet:
        report_json_path = ROOT / "reports" / f"sync_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        print(f"   Report saved: {report_json_path}")
        print(f"\n🔁 Sync pipeline {'completed successfully' if r['success'] else 'finished with errors'}")

    if quiet:
        print(json.dumps(r, indent=2, default=str))

    return 0 if r["success"] else 1


if __name__ == "__main__":
    sys.exit(main())
