"""Synthetic, local-only agency workflow harness for deterministic E2E tests.

This module intentionally uses in-memory state and the existing real-estate domain
primitives. It never calls CRM, schedulers, memory backends, or external services.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping
from uuid import uuid5, NAMESPACE_URL

from agents.real_estate_domain import (
    FollowUpState,
    FollowUpStateMachine,
    Property,
    PropertyInventoryRepository,
    QualificationStatus,
    match_properties,
    qualify_lead,
)


TEST_TENANT_A = "agency-test-alpha"
TEST_TENANT_B = "agency-test-beta"


@dataclass(frozen=True)
class WorkflowResult:
    tenant_id: str
    correlation_id: str
    lead_id: str
    status: str
    qualification: str
    matches: tuple[str, ...]
    follow_up_state: str
    handoff_required: bool
    handoff_reason: str | None
    audit: tuple[dict[str, Any], ...]


class AgencyTestHarness:
    """Run a complete agency flow with isolated, deterministic test state."""

    def __init__(self, tenant_id: str):
        if not tenant_id.startswith("agency-test-"):
            raise ValueError("harness accepts synthetic agency-test tenants only")
        self.tenant_id = tenant_id
        self.repository = PropertyInventoryRepository()
        self._processed: dict[str, WorkflowResult] = {}
        self._audit: list[dict[str, Any]] = []

    def seed_fixture_inventory(self) -> None:
        """Seed only synthetic records; unverified records remain non-recommendable."""
        self.repository.add(Property(
            f"{self.tenant_id}-verified-pune", "Synthetic Pune Home", "Pune", 2,
            6000000, True, "agency-test-fixture", f"fixture:{self.tenant_id}:pune",
        ))
        self.repository.add(Property(
            f"{self.tenant_id}-unverified-pune", "Synthetic Unverified Home", "Pune", 2,
            6100000, False, "agency-test-fixture", f"fixture:{self.tenant_id}:unverified",
        ))

    def run(self, lead: Mapping[str, Any], *, request_id: str = "lead-001") -> WorkflowResult:
        correlation_id = str(uuid5(NAMESPACE_URL, f"quickkitai:{self.tenant_id}:{request_id}"))
        if request_id in self._processed:
            self._record("workflow.idempotent_replay", correlation_id, request_id)
            return self._processed[request_id]

        lead_id = f"{self.tenant_id}:{request_id}"
        self._record("lead.received", correlation_id, lead_id)
        qualification = qualify_lead(lead)
        self._record("lead.qualified", correlation_id, lead_id, status=qualification.status.value)

        if qualification.status is not QualificationStatus.QUALIFIED:
            result = self._result(
                correlation_id, lead_id, qualification.status.value, (),
                FollowUpState.NEW, True, "lead_needs_human_review",
            )
            self._processed[request_id] = result
            return result

        matches = match_properties(lead, self.repository)
        self._record("property.matched", correlation_id, lead_id, matches=[p.property_id for p in matches])
        if not matches:
            result = self._result(
                correlation_id, lead_id, "no_verified_match", (),
                FollowUpState.NEW, True, "no_verified_property_match",
            )
            self._processed[request_id] = result
            return result

        self._record("followup.started", correlation_id, lead_id, state=FollowUpState.ACTIVE.value)
        result = self._result(
            correlation_id, lead_id, "matched", tuple(p.property_id for p in matches),
            FollowUpState.ACTIVE, False, None,
        )
        self._processed[request_id] = result
        return result

    def _result(self, correlation_id: str, lead_id: str, status: str,
                matches: tuple[str, ...], state: FollowUpState,
                handoff_required: bool, handoff_reason: str | None) -> WorkflowResult:
        return WorkflowResult(
            self.tenant_id, correlation_id, lead_id, status,
            "qualified" if status == "matched" else status, matches, state.value,
            handoff_required, handoff_reason, tuple(self._audit),
        )

    def _record(self, event: str, correlation_id: str, entity_id: str, **data: Any) -> None:
        self._audit.append({
            "event": event, "tenant_id": self.tenant_id,
            "correlation_id": correlation_id, "entity_id": entity_id, **data,
        })

    @property
    def audit_records(self) -> tuple[dict[str, Any], ...]:
        return tuple(self._audit)

    def transition_followup(self, state: FollowUpState | str, event: str) -> FollowUpState:
        """Expose the existing state machine without creating external side effects."""
        return FollowUpStateMachine.transition(state, event)
