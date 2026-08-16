import unittest

from agents.agency_test_harness import (
    AgencyTestHarness,
    TEST_TENANT_A,
    TEST_TENANT_B,
)
from agents.real_estate_domain import FollowUpState


VALID_LEAD = {
    "budget_min": 5000000,
    "budget_max": 7000000,
    "locations": ["Pune"],
    "bhk": 2,
    "timeline_days": 30,
    "consent": True,
}


class AgencyTestHarnessTests(unittest.TestCase):
    def test_deterministic_end_to_end_flow_has_correlation_and_audit(self):
        harness = AgencyTestHarness(TEST_TENANT_A)
        harness.seed_fixture_inventory()
        result = harness.run(VALID_LEAD, request_id="lead-001")

        self.assertEqual(result.status, "matched")
        self.assertEqual(result.matches, (f"{TEST_TENANT_A}-verified-pune",))
        self.assertEqual(result.follow_up_state, FollowUpState.ACTIVE.value)
        self.assertFalse(result.handoff_required)
        self.assertTrue(result.correlation_id)
        self.assertEqual({r["correlation_id"] for r in result.audit}, {result.correlation_id})
        self.assertEqual([r["event"] for r in result.audit], [
            "lead.received", "lead.qualified", "property.matched", "followup.started",
        ])

    def test_tenant_isolation_and_unverified_records_are_never_recommended(self):
        alpha = AgencyTestHarness(TEST_TENANT_A)
        beta = AgencyTestHarness(TEST_TENANT_B)
        alpha.seed_fixture_inventory()
        beta.seed_fixture_inventory()
        alpha_result = alpha.run(VALID_LEAD, request_id="same-lead")
        beta_result = beta.run(VALID_LEAD, request_id="same-lead")

        self.assertEqual(alpha_result.matches, (f"{TEST_TENANT_A}-verified-pune",))
        self.assertEqual(beta_result.matches, (f"{TEST_TENANT_B}-verified-pune",))
        self.assertNotEqual(alpha_result.matches, beta_result.matches)
        self.assertNotIn("unverified", alpha_result.matches[0])
        self.assertNotIn("unverified", beta_result.matches[0])
        self.assertNotEqual(alpha_result.correlation_id, beta_result.correlation_id)

    def test_idempotency_replays_same_result_without_duplicate_business_events(self):
        harness = AgencyTestHarness(TEST_TENANT_A)
        harness.seed_fixture_inventory()
        first = harness.run(VALID_LEAD, request_id="lead-007")
        second = harness.run(VALID_LEAD, request_id="lead-007")

        self.assertEqual(first, second)
        self.assertEqual([r["event"] for r in harness.audit_records], [
            "lead.received", "lead.qualified", "property.matched", "followup.started",
            "workflow.idempotent_replay",
        ])

    def test_incomplete_lead_requires_human_handoff(self):
        harness = AgencyTestHarness(TEST_TENANT_A)
        result = harness.run({"consent": True}, request_id="needs-info")

        self.assertEqual(result.status, "needs_info")
        self.assertTrue(result.handoff_required)
        self.assertEqual(result.handoff_reason, "lead_needs_human_review")
        self.assertEqual(result.matches, ())

    def test_no_verified_match_requires_human_handoff(self):
        harness = AgencyTestHarness(TEST_TENANT_A)
        harness.seed_fixture_inventory()
        no_match = {**VALID_LEAD, "locations": ["Delhi"]}
        result = harness.run(no_match, request_id="no-match")

        self.assertEqual(result.status, "no_verified_match")
        self.assertTrue(result.handoff_required)
        self.assertEqual(result.handoff_reason, "no_verified_property_match")
        self.assertEqual(result.matches, ())

    def test_only_synthetic_tenants_are_accepted(self):
        with self.assertRaisesRegex(ValueError, "synthetic"):
            AgencyTestHarness("production-client")


if __name__ == "__main__":
    unittest.main()
