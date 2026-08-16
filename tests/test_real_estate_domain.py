import sqlite3
import unittest
from unittest.mock import Mock

from agents.real_estate_domain import (
    DryRunNotAllowedError,
    FollowUpState,
    FollowUpStateMachine,
    LeadQualification,
    ProductionSiteVisitAdapter,
    Property,
    PropertyInventoryRepository,
    QualificationStatus,
    SiteVisitRequest,
    match_properties,
    qualify_lead,
    schedule_site_visit,
)


VALID_LEAD = {
    "budget_min": 5000000,
    "budget_max": 7000000,
    "locations": ["Pune"],
    "bhk": 2,
    "timeline_days": 30,
    "consent": True,
}


class RealEstateDomainTests(unittest.TestCase):
    def test_qualification_is_deterministic_and_requires_all_fields(self):
        result = qualify_lead(VALID_LEAD)
        self.assertEqual(result, LeadQualification(QualificationStatus.QUALIFIED, (), 100))
        self.assertEqual(qualify_lead(VALID_LEAD), result)
        missing = qualify_lead({**VALID_LEAD, "consent": None})
        self.assertIs(missing.status, QualificationStatus.NEEDS_INFO)
        self.assertIn("explicit_consent_required", missing.reasons)

    def test_explicit_consent_denial_is_hard_stop(self):
        result = qualify_lead({**VALID_LEAD, "consent": False})
        self.assertIs(result.status, QualificationStatus.NOT_QUALIFIED)
        self.assertEqual(result.score, 0)

    def test_inventory_excludes_unverified_records_by_default(self):
        repository = PropertyInventoryRepository(sqlite3.connect(":memory:"))
        repository.add(Property("p-unverified", "Unverified", "Pune", 2, 6000000, False, "import", "row-1"))
        repository.add(Property("p-verified", "Verified", "Pune", 2, 6000000, True, "crm", "crm-1"))
        self.assertEqual([p.property_id for p in repository.list()], ["p-verified"])
        self.assertIsNone(repository.get("p-unverified"))
        self.assertFalse(repository.get("p-unverified", verified_only=False).verified)
        self.assertEqual([p.property_id for p in match_properties(VALID_LEAD, repository)], ["p-verified"])

    def test_inventory_requires_source_metadata(self):
        repository = PropertyInventoryRepository()
        with self.assertRaisesRegex(ValueError, "source"):
            repository.add(Property("p1", "Missing source", "Pune", 2, 6000000, True, "", ""))

    def test_matcher_filters_location_bhk_and_budget_deterministically(self):
        repository = PropertyInventoryRepository()
        repository.add(Property("p2", "Far", "Mumbai", 2, 6000000, True, "crm", "2"))
        repository.add(Property("p3", "Wrong BHK", "Pune", 3, 6000000, True, "crm", "3"))
        repository.add(Property("p4", "Too expensive", "Pune", 2, 9000000, True, "crm", "4"))
        repository.add(Property("p1", "Match", "Pune", 2, 6000000, True, "crm", "1"))
        self.assertEqual([p.property_id for p in match_properties(VALID_LEAD, repository)], ["p1"])

    def test_followup_state_machine_handles_reactivation_and_rejects_invalid_edges(self):
        state = FollowUpState.NEW
        state = FollowUpStateMachine.transition(state, "start")
        state = FollowUpStateMachine.transition(state, "pause")
        state = FollowUpStateMachine.transition(state, "reactivate")
        self.assertIs(FollowUpStateMachine.transition(state, "start"), FollowUpState.ACTIVE)
        with self.assertRaisesRegex(ValueError, "invalid follow-up transition"):
            FollowUpStateMachine.transition(FollowUpState.CLOSED, "start")

    def test_production_scheduler_refuses_dry_run_and_requires_real_booking_id(self):
        request = SiteVisitRequest("lead-1", "p-1", "2026-09-01T10:00:00+05:30", "Asia/Kolkata")
        booking = Mock(return_value={"appointment_id": "visit-1"})
        adapter = ProductionSiteVisitAdapter(booking)
        with self.assertRaises(DryRunNotAllowedError):
            schedule_site_visit(request, adapter, dry_run=True)
        booking.assert_not_called()
        self.assertEqual(schedule_site_visit(request, adapter), {"appointment_id": "visit-1", "mode": "production"})
        booking.assert_called_once_with(request)
        broken = ProductionSiteVisitAdapter(lambda _request: {})
        with self.assertRaisesRegex(RuntimeError, "appointment_id"):
            schedule_site_visit(request, broken)


if __name__ == "__main__":
    unittest.main()
