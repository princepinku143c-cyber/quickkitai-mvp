"""Tests for property inventory, CRM, n8n, and Google Calendar modules."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agents.property_inventory import Property, PropertyInventory
from agents.crm_client import CRMClient, LeadInput
from agents.n8n_client import N8NClient
from agents.google_calendar import GoogleCalendarClient


class PropertyInventoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "test_inventory.db"
        self.inv = PropertyInventory(self.db_path)

    def tearDown(self):
        self.tmp.cleanup()

    def _sample(self, pid: str, city: str = "Bhubaneswar", bhk: int = 3, price_inr: float = 5000000, verified: int = 1, source_ref: str = "test_ref", available: int = 1, **kwargs) -> Property:
        prop = Property(
            property_id=pid,
            title=kwargs.get("title", f"Property {pid}"),
            project="Test",
            builder="Builder",
            city=city,
            locality="Test Locality",
            property_type="apartment",
            bhk=bhk,
            area_sqft=1500,
            price_inr=price_inr,
            possession="2027-01",
            amenities="gym, parking",
            source="test",
            source_ref=source_ref,
            verified=verified,
            available=available,
        )
        return prop

    def test_add_and_get(self):
        prop = self._sample("T001")
        self.assertTrue(self.inv.add(prop))
        got = self.inv.get("T001")
        self.assertIsNotNone(got)
        self.assertEqual(got.property_id, "T001")
        self.assertEqual(got.title, "Property T001")

    def test_verified_requires_source_ref(self):
        prop = self._sample("T002", verified=1, source_ref="")
        with self.assertRaises(ValueError):
            self.inv.add(prop)

    def test_unverified_not_listed_default(self):
        prop = self._sample("T003", verified=0, source_ref="")
        self.assertTrue(self.inv.add(prop))
        self.assertIsNone(self.inv.get("T003", verified_only=True))

    def test_verified_listed(self):
        prop = self._sample("T004", verified=1, source_ref="ref")
        self.assertTrue(self.inv.add(prop))
        self.assertIsNotNone(self.inv.get("T004"))

    def test_list_filters(self):
        self.inv.add(self._sample("T005", city="Bhubaneswar"))
        self.inv.add(self._sample("T006", city="Cuttack"))
        self.inv.add(self._sample("T007", city="Bhubaneswar", bhk=2))
        c = self.inv.list(city="Bhubaneswar", verified_only=False)
        self.assertEqual(len(c), 2)
        b = self.inv.list(bhk=2, verified_only=False)
        self.assertEqual(len(b), 1)

    def test_match_budget(self):
        self.inv.add(self._sample("T008", price_inr=4000000))
        self.inv.add(self._sample("T009", price_inr=9000000))
        matches = self.inv.match(max_budget=5000000)
        ids = [m["property_id"] for m in matches]
        self.assertIn("T008", ids)
        self.assertNotIn("T009", ids)

    def test_availability_toggle(self):
        self.inv.add(self._sample("T010"))
        self.assertTrue(self.inv.set_availability("T010", False))
        listed = self.inv.list(verified_only=False)
        for p in listed:
            if p.property_id == "T010":
                self.assertEqual(p.available, 0)

    def test_stats(self):
        self.inv.add(self._sample("T011"))
        stats = self.inv.stats()
        self.assertGreaterEqual(stats["total"], 1)

    def test_sample_data_load(self):
        count = self.inv.load_sample_data()
        self.assertGreater(count, 0)
        stats = self.inv.stats()
        self.assertGreaterEqual(stats["total"], 5)

    def test_csv_roundtrip(self):
        self.inv.load_sample_data()
        csv_path = Path(self.tmp.name) / "export.csv"
        exported = self.inv.export_csv(csv_path)
        self.assertGreater(exported, 0)
        # Import into new db
        new_db = Path(self.tmp.name) / "new.db"
        inv2 = PropertyInventory(new_db)
        result = inv2.import_csv(csv_path, source="import_test")
        self.assertGreater(result["added"], 0)


class CRMClientTests(unittest.TestCase):
    def setUp(self):
        self.crm = CRMClient(base_url="", api_key="")

    def test_mode_dry_run(self):
        self.assertEqual(self.crm.mode, "dry_run")
        self.assertFalse(self.crm.configured)

    def test_health_dry_run(self):
        result = self.crm.health()
        self.assertTrue(result.get("dry_run"))

    def test_list_leads_dry_run(self):
        result = self.crm.list_leads()
        self.assertTrue(result.get("dry_run"))

    def test_create_lead_dry_run(self):
        lead = LeadInput(name="Test Lead", email="test@test.com")
        result = self.crm.create_lead(lead)
        self.assertTrue(result.get("dry_run"))
        self.assertIn("id", result.get("data", {}))

    def test_create_company_dry_run(self):
        result = self.crm.create_company("Test Corp")
        self.assertTrue(result.get("dry_run"))

    def test_create_opportunity_dry_run(self):
        result = self.crm.create_opportunity("Test Deal")
        self.assertTrue(result.get("dry_run"))

    def test_search_leads_dry_run(self):
        result = self.crm.search_leads("test")
        self.assertTrue(result.get("dry_run"))

    def test_update_lead_stage_dry_run(self):
        result = self.crm.update_lead_stage("person_123", "QUALIFIED")
        self.assertTrue(result.get("dry_run"))

    def test_add_note_dry_run(self):
        result = self.crm.add_note("person_123", "Follow up next week")
        self.assertTrue(result.get("dry_run"))


class N8NClientTests(unittest.TestCase):
    def setUp(self):
        self.n8n = N8NClient(base_url="", api_key="")

    def test_mode_dry_run(self):
        self.assertEqual(self.n8n.mode, "dry_run")
        self.assertFalse(self.n8n.configured)

    def test_health_dry_run(self):
        result = self.n8n.health()
        self.assertTrue(result.get("dry_run"))

    def test_list_workflows_dry_run(self):
        result = self.n8n.list_workflows()
        self.assertTrue(result.get("dry_run"))

    def test_get_workflow_dry_run(self):
        result = self.n8n.get_workflow("wf_123")
        self.assertTrue(result.get("dry_run"))

    def test_create_workflow_dry_run(self):
        result = self.n8n.create_workflow("Test", [])
        self.assertTrue(result.get("dry_run"))

    def test_activate_workflow_dry_run(self):
        result = self.n8n.activate_workflow("wf_123")
        self.assertTrue(result.get("dry_run"))

    def test_execute_workflow_dry_run(self):
        result = self.n8n.execute_workflow("wf_123")
        self.assertTrue(result.get("dry_run"))

    def test_list_executions_dry_run(self):
        result = self.n8n.list_executions()
        self.assertTrue(result.get("dry_run"))

    def test_trigger_webhook_dry_run(self):
        result = self.n8n.trigger_webhook("lead_hook", {"name": "test"})
        self.assertTrue(result.get("dry_run"))


class GoogleCalendarTests(unittest.TestCase):
    def setUp(self):
        self.cal = GoogleCalendarClient(credentials_file="")

    def test_mode_dry_run(self):
        self.assertEqual(self.cal.mode, "dry_run")
        self.assertFalse(self.cal.configured)

    def test_health(self):
        h = self.cal.health()
        self.assertEqual(h["mode"], "dry_run")

    def test_list_events_dry_run(self):
        events = self.cal.list_events()
        self.assertIsInstance(events, list)

    def test_create_event_dry_run(self):
        result = self.cal.create_event(
            "Site Visit Test",
            "2026-12-01T10:00:00",
            "2026-12-01T10:30:00",
        )
        self.assertTrue(result.get("dry_run"))

    def test_find_free_slots_dry_run(self):
        slots = self.cal.find_free_slots("2026-12-01")
        self.assertIsInstance(slots, list)
        self.assertGreater(len(slots), 0)

    def test_update_event_dry_run(self):
        result = self.cal.update_event("ev_123", summary="Updated")
        self.assertTrue(result.get("dry_run"))

    def test_cancel_event_dry_run(self):
        result = self.cal.cancel_event("ev_123")
        self.assertTrue(result.get("dry_run"))


if __name__ == "__main__":
    unittest.main()
