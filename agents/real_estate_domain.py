"""Deterministic, data-safe real-estate workflow primitives.

This module deliberately does not seed or fabricate inventory.  Inventory is
accepted as unverified until an operator supplies a verification flag and a
source reference; matching only considers verified, available records.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Iterable, Mapping, Protocol


class QualificationStatus(str, Enum):
    QUALIFIED = "qualified"
    NEEDS_INFO = "needs_info"
    NOT_QUALIFIED = "not_qualified"


@dataclass(frozen=True)
class LeadQualification:
    status: QualificationStatus
    reasons: tuple[str, ...]
    score: int


def _int_value(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    return number if number >= 0 else None


def _locations(value: Any) -> set[str]:
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, (list, tuple, set)):
        return set()
    return {str(item).strip().casefold() for item in value if str(item).strip()}


def qualify_lead(lead: Mapping[str, Any]) -> LeadQualification:
    """Qualify a lead without LLMs or implicit defaults.

    Required fields are budget_min/budget_max, locations, bhk and timeline_days.
    ``consent`` must explicitly be True. Missing or malformed details require
    more information; explicit consent=False is a hard stop.
    """
    reasons: list[str] = []
    budget_min = _int_value(lead.get("budget_min"))
    budget_max = _int_value(lead.get("budget_max"))
    if budget_min is None or budget_max is None or budget_min > budget_max:
        reasons.append("valid_budget_required")

    if not _locations(lead.get("locations", lead.get("location"))):
        reasons.append("location_required")

    bhk = _int_value(lead.get("bhk"))
    if bhk is None or bhk < 1:
        reasons.append("bhk_required")

    timeline = _int_value(lead.get("timeline_days"))
    if timeline is None:
        reasons.append("timeline_required")

    consent = lead.get("consent")
    if consent is not True:
        reasons.append("explicit_consent_required")

    if consent is False:
        return LeadQualification(QualificationStatus.NOT_QUALIFIED, tuple(reasons), 0)
    if reasons:
        return LeadQualification(QualificationStatus.NEEDS_INFO, tuple(reasons), 0)
    return LeadQualification(QualificationStatus.QUALIFIED, (), 100)


@dataclass(frozen=True)
class Property:
    property_id: str
    title: str
    location: str
    bhk: int
    price: int
    verified: bool
    source: str
    source_ref: str
    available: bool = True


PROPERTY_SCHEMA = """
CREATE TABLE IF NOT EXISTS properties (
  property_id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  location TEXT NOT NULL,
  bhk INTEGER NOT NULL CHECK (bhk > 0),
  price INTEGER NOT NULL CHECK (price >= 0),
  verified INTEGER NOT NULL DEFAULT 0 CHECK (verified IN (0, 1)),
  source TEXT NOT NULL,
  source_ref TEXT NOT NULL,
  available INTEGER NOT NULL DEFAULT 1 CHECK (available IN (0, 1))
)
"""


class PropertyInventoryRepository:
    """SQLite-backed inventory repository with verified-data boundaries."""

    def __init__(self, connection: sqlite3.Connection | None = None):
        self.connection = connection or sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        self.connection.execute(PROPERTY_SCHEMA)
        self.connection.commit()

    def add(self, property: Property) -> None:
        if not property.source.strip() or not property.source_ref.strip():
            raise ValueError("property source and source_ref are required")
        if property.verified and not property.source_ref.strip():
            raise ValueError("verified properties require source_ref")
        self.connection.execute(
            """INSERT OR REPLACE INTO properties
               (property_id,title,location,bhk,price,verified,source,source_ref,available)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (property.property_id, property.title, property.location, property.bhk,
             property.price, int(property.verified), property.source,
             property.source_ref, int(property.available)),
        )
        self.connection.commit()

    def list(self, *, verified_only: bool = True, available_only: bool = True) -> tuple[Property, ...]:
        clauses: list[str] = []
        if verified_only:
            clauses.append("verified = 1")
        if available_only:
            clauses.append("available = 1")
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        rows = self.connection.execute(
            "SELECT * FROM properties" + where + " ORDER BY property_id"
        ).fetchall()
        return tuple(self._from_row(row) for row in rows)

    def get(self, property_id: str, *, verified_only: bool = True) -> Property | None:
        row = self.connection.execute(
            "SELECT * FROM properties WHERE property_id = ?" +
            (" AND verified = 1" if verified_only else ""), (property_id,)
        ).fetchone()
        return self._from_row(row) if row else None

    @staticmethod
    def _from_row(row: sqlite3.Row) -> Property:
        return Property(row["property_id"], row["title"], row["location"], row["bhk"],
                        row["price"], bool(row["verified"]), row["source"],
                        row["source_ref"], bool(row["available"]))


def match_properties(lead: Mapping[str, Any], repository: PropertyInventoryRepository) -> tuple[Property, ...]:
    """Return only verified available properties matching explicit lead bounds."""
    budget_min = _int_value(lead.get("budget_min"))
    budget_max = _int_value(lead.get("budget_max"))
    bhk = _int_value(lead.get("bhk"))
    locations = _locations(lead.get("locations", lead.get("location")))
    if budget_min is None or budget_max is None or bhk is None or not locations:
        return ()
    candidates = [p for p in repository.list() if p.location.strip().casefold() in locations
                  and p.bhk == bhk and budget_min <= p.price <= budget_max]
    return tuple(sorted(candidates, key=lambda p: (abs(p.price - budget_max), p.property_id)))


class FollowUpState(str, Enum):
    NEW = "new"
    ACTIVE = "active"
    PAUSED = "paused"
    REACTIVATION_DUE = "reactivation_due"
    CLOSED = "closed"


class FollowUpStateMachine:
    _TRANSITIONS = {
        (FollowUpState.NEW, "start"): FollowUpState.ACTIVE,
        (FollowUpState.ACTIVE, "pause"): FollowUpState.PAUSED,
        (FollowUpState.PAUSED, "reactivate"): FollowUpState.REACTIVATION_DUE,
        (FollowUpState.REACTIVATION_DUE, "start"): FollowUpState.ACTIVE,
        (FollowUpState.ACTIVE, "close"): FollowUpState.CLOSED,
        (FollowUpState.PAUSED, "close"): FollowUpState.CLOSED,
        (FollowUpState.REACTIVATION_DUE, "close"): FollowUpState.CLOSED,
    }

    @classmethod
    def transition(cls, state: FollowUpState | str, event: str) -> FollowUpState:
        current = FollowUpState(state)
        try:
            return cls._TRANSITIONS[(current, event)]
        except KeyError as exc:
            raise ValueError(f"invalid follow-up transition: {current.value} + {event}") from exc


@dataclass(frozen=True)
class SiteVisitRequest:
    lead_id: str
    property_id: str
    starts_at: str
    timezone: str


class SiteVisitAdapter(Protocol):
    def book(self, request: SiteVisitRequest, *, dry_run: bool = False) -> Mapping[str, Any]: ...


class DryRunNotAllowedError(RuntimeError):
    pass


class ProductionSiteVisitAdapter:
    """Adapter around a real booking function; never reports dry-run as booked."""

    def __init__(self, booking_function: Callable[[SiteVisitRequest], Mapping[str, Any]]):
        self._booking_function = booking_function

    def book(self, request: SiteVisitRequest, *, dry_run: bool = False) -> Mapping[str, Any]:
        if dry_run:
            raise DryRunNotAllowedError("production site-visit scheduling refuses dry_run")
        result = dict(self._booking_function(request))
        if not result.get("appointment_id"):
            raise RuntimeError("booking adapter returned no appointment_id")
        result["mode"] = "production"
        return result


def schedule_site_visit(request: SiteVisitRequest, adapter: SiteVisitAdapter, *, dry_run: bool = False) -> Mapping[str, Any]:
    return adapter.book(request, dry_run=dry_run)
