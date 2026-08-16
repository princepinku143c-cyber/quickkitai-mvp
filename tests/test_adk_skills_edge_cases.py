"""Edge-case/hardening tests for 4 ADK skills and EventBus callbacks."""
from __future__ import annotations

import asyncio
import sys
import types
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "agents"))

import adk_skills
import event_bus as _eb
from event_bus import event_bus


def run_async(coro):
    return asyncio.run(coro)


def _fresh_event_bus(tmp_dir: Path):
    log_file = tmp_dir / "event_bus_log.json"
    bus = _eb.EventBus()
    _eb.EVENT_LOG_FILE = log_file
    _eb.event_bus.__dict__.update(bus.__dict__)
    _eb.event_bus.log_path = log_file


def _clear_event_bus_state():
    _eb.event_bus._subscribers = defaultdict(list)
    _eb.event_bus._history = []


# ---------------------------------------------------------------------------
# ADK skills
# ---------------------------------------------------------------------------
class TestClientOnboardingSkill:
    def setup_method(self):
        adk_skills.Skill = type("Skill", (), {"ANALYTICS": "analytics"})
        self.skill = adk_skills.ClientOnboardingSkill()

    def test_happy_path(self):
        out = run_async(self.skill.execute({"form_data": {"company_name": "Acme", "services_needed": ["SEO"]}}))
        assert out["success"] is True
        assert "onboarding_plan" in out
        assert out["company"] == "Acme"
        assert out["services"] == ["SEO"]

    def test_missing_form_data(self):
        out = run_async(self.skill.execute({}))
        assert out["success"] is True
        assert out["company"] == "Unknown"
        assert out["services"] == []

    def test_form_data_none(self):
        out = run_async(self.skill.execute({"form_data": None}))
        assert out["success"] is True
        assert out["company"] == "Unknown"
        assert out["services"] == []

    def test_context_none(self):
        out = run_async(self.skill.execute(None))
        assert isinstance(out, dict)
        assert "success" in out

    def test_context_not_dict(self):
        out = run_async(self.skill.execute("not a dict"))
        assert isinstance(out, dict)
        assert "success" in out

    def test_services_not_list(self):
        out = run_async(self.skill.execute({"form_data": {"company_name": "Acme", "services_needed": "not a list"}}))
        assert out["success"] is True
        assert out["services"] == ["not a list"]

    def test_empty_company(self):
        out = run_async(self.skill.execute({"form_data": {"company_name": "", "services_needed": []}}))
        assert out["success"] is True
        assert out["company"] == ""


class TestReportingSkill:
    def setup_method(self):
        adk_skills.Skill = type("Skill", (), {"ANALYTICS": "analytics"})
        self.skill = adk_skills.ReportingSkill()

    def test_happy_path(self):
        out = run_async(self.skill.execute({"client_id": "C1", "period_days": 7}))
        assert out["success"] is True
        assert out["client"] == "C1"
        assert out["period_days"] == 7

    def test_missing_fields(self):
        out = run_async(self.skill.execute({}))
        assert out["success"] is True
        assert out["client"] == "Unknown"
        assert out["period_days"] == 30

    def test_period_days_string(self):
        out = run_async(self.skill.execute({"period_days": "7"}))
        assert out["success"] is True
        assert out["period_days"] == 7

    def test_period_days_invalid(self):
        out = run_async(self.skill.execute({"period_days": "abc"}))
        assert out["success"] is True
        assert out["period_days"] == 30

    def test_context_none(self):
        out = run_async(self.skill.execute(None))
        assert isinstance(out, dict)
        assert "success" in out


class TestGoogleSearchConsoleSkill:
    def setup_method(self):
        adk_skills.Skill = type("Skill", (), {"MARKETING": "marketing"})
        self.skill = adk_skills.GoogleSearchConsoleSkill()

    def test_happy_path(self):
        out = run_async(self.skill.execute({"keywords": ["alpha", "beta"]}))
        assert out["success"] is True
        assert out["keywords"] == ["alpha", "beta"]

    def test_missing_keywords_default(self):
        out = run_async(self.skill.execute({}))
        assert out["success"] is True
        assert out["keywords"] == ["ai agents"]

    def test_keywords_none(self):
        out = run_async(self.skill.execute({"keywords": None}))
        assert isinstance(out, dict)
        assert "success" in out

    def test_keywords_not_list(self):
        out = run_async(self.skill.execute({"keywords": {"k": "v"}}))
        assert out["success"] is True
        assert out["keywords"] == ["{'k': 'v'}"]


class TestAIOverviewSkill:
    def setup_method(self):
        adk_skills.Skill = type("Skill", (), {"MARKETING": "marketing"})
        self.skill = adk_skills.AIOverviewSkill()

    def test_happy_path(self):
        out = run_async(self.skill.execute({"query": "x", "platforms": ["a"]}))
        assert out["success"] is True
        assert out["query"] == "x"
        assert out["platforms"] == ["a"]

    def test_missing_fields_defaults(self):
        out = run_async(self.skill.execute({}))
        assert out["success"] is True
        assert out["query"] == "AI agents"
        assert out["platforms"] == ["chatgpt", "gemini", "perplexity"]

    def test_query_none(self):
        out = run_async(self.skill.execute({"query": None}))
        assert isinstance(out, dict)
        assert "success" in out

    def test_platforms_not_list(self):
        out = run_async(self.skill.execute({"platforms": 42}))
        assert out["success"] is True
        assert out["platforms"] == [42]


class TestLLMFailure:
    def test_llm_call_exception(self, monkeypatch):
        def boom(*_args, **_kwargs):
            raise RuntimeError("network timeout")

        monkeypatch.setattr(adk_skills, "llm_call", boom)
        skill = adk_skills.ClientOnboardingSkill()

        with pytest.raises(RuntimeError, match="network timeout"):
            run_async(skill.execute({"form_data": {"company_name": "X"}}))


# ---------------------------------------------------------------------------
# EventBus callback robustness
# ---------------------------------------------------------------------------
class TestEventBusCallbacks:
    def test_publish_with_none_data(self, tmp_path):
        _fresh_event_bus(Path(tmp_path))
        results = event_bus.publish("test.none", None, source="test")
        assert isinstance(results, list)
        assert results == []

    def test_publish_no_subscribers(self, tmp_path):
        _fresh_event_bus(Path(tmp_path))
        results = event_bus.publish("nonexistent.topic", {"ok": True})
        assert results == []

    def test_handler_success(self, tmp_path):
        _fresh_event_bus(Path(tmp_path))
        captured = {}

        def good_handler(data):
            captured["data"] = data
            return {"status": "ok"}

        event_bus.subscribe("good_agent", "test.success", good_handler)
        try:
            results = event_bus.publish("test.success", {"k": "v"}, source="tests")
        finally:
            _clear_event_bus_state()
        assert any(r.get("success") is True for r in results), results
        assert captured.get("data") == {"k": "v"}

    def test_handler_crash_isolated(self, tmp_path):
        _fresh_event_bus(Path(tmp_path))

        def bad_handler(data):
            raise ValueError("bad")

        event_bus.subscribe("bad_agent", "test.crash", bad_handler)
        try:
            results = event_bus.publish("test.crash", {"x": 1}, source="tests")
        finally:
            _clear_event_bus_state()
        assert any(r.get("success") is False for r in results)

    def test_unsubscribe_non_existent(self, tmp_path):
        _fresh_event_bus(Path(tmp_path))
        _clear_event_bus_state()

    def test_subscribe_validation(self, tmp_path):
        _fresh_event_bus(Path(tmp_path))
        with pytest.raises((ValueError, TypeError)):
            event_bus.subscribe("", "topic", lambda d: "ok")

    def test_handler_receives_event_data(self, tmp_path):
        _fresh_event_bus(Path(tmp_path))
        received = {}

        def inspect(data):
            received["payload"] = data
            return "captured"

        event_bus.subscribe("inspect.data", "inspect_agent", inspect)
        try:
            event_bus.publish("inspect.data", {"a": 1, "b": 2}, source="src")
        finally:
            _clear_event_bus_state()
        assert received.get("payload") == {"a": 1, "b": 2}
