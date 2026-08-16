#!/usr/bin/env python3
"""
QuickKitAI — Agent Verification System
========================================
Tests ALL agents with sample data and reports PASS/FAIL status.
Provides detailed output, execution time, and error traces.

Usage:
    python verify_agents.py                  # Test all agents
    python verify_agents.py --agent sales    # Test specific agent
    python verify_agents.py --json           # JSON output
    python verify_agents.py --pipeline       # Test pipelines too

Returns exit code 0 only if ALL agents pass.
"""

from __future__ import annotations

import argparse
import asyncio
import importlib
import json
import logging
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from datetime import timedelta
from typing import Any, Optional

# ── Setup paths ──────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
AGENTS_DIR = BASE_DIR / "agents"
sys.path.insert(0, str(BASE_DIR))

# ── Logging ──────────────────────────────────────────────────────────────
logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
logger = logging.getLogger("verify_agents")


# ═══════════════════════════════════════════════════════════════════════════
# Test Cases
# ═══════════════════════════════════════════════════════════════════════════

TEST_CASES: dict[str, list[dict[str, Any]]] = {
    "sales_agent": [
        {
            "name": "lead.created — basic",
            "event_type": "lead.created",
            "record": {
                "id": "test-lead-001",
                "name": "John Smith",
                "email": "john@acmecorp.com",
                "company": "Acme Corp",
                "industry": "Technology",
                "budget": 50000,
                "role": "CEO",
                "need": "CRM automation",
                "timeline": "This month",
            },
            "task_id": "verify-sales-001",
            "expect": {"action_taken": "lead_outreach_generated", "outreach_ready": True},
        },
        {
            "name": "lead.created — no company",
            "event_type": "lead.created",
            "record": {
                "id": "test-lead-002",
                "name": "Jane Doe",
                "email": "jane@example.com",
                "company": "",
            },
            "task_id": "verify-sales-002",
            "expect": {"action_taken": "lead_outreach_generated"},
        },
        {
            "name": "deal.created",
            "event_type": "deal.created",
            "record": {
                "id": "test-deal-001",
                "name": "Enterprise Deal",
                "amount": 50000,
                "company": {"name": "Big Corp Inc"},
            },
            "task_id": "verify-sales-003",
            "expect": {"action_taken": "deal_tracked"},
        },
    ],
    "intel_agent": [
        {
            "name": "deal.stage.updated — progression",
            "event_type": "deal.stage.updated",
            "record": {
                "id": "test-deal-010",
                "name": "Growth Deal",
                "amount": 25000,
                "stage": "NEGOTIATION",
                "previous_stage": "PROPOSAL",
                "createdAt": (datetime.now(timezone.utc)).isoformat(),
            },
            "task_id": "verify-intel-001",
            "expect": {"action_taken": "deal_analysis_complete"},
        },
        {
            "name": "deal.stage.updated — regression",
            "event_type": "deal.stage.updated",
            "record": {
                "id": "test-deal-011",
                "name": "Stalled Deal",
                "amount": 10000,
                "stage": "SCREENING",
                "previous_stage": "MEETING",
            },
            "task_id": "verify-intel-002",
            "expect": {"action_taken": "deal_analysis_complete"},
        },
    ],
    "ops_agent": [
        {
            "name": "followup.due — overdue",
            "event_type": "followup.due",
            "record": {
                "id": "test-lead-020",
                "leadName": "Alice Johnson",
                "task": "Send proposal",
                "due_date": (datetime.now(timezone.utc) - timedelta(days=3)).isoformat(),
            },
            "task_id": "verify-ops-001",
            "expect": {"action_taken": "followup_processed"},
        },
        {
            "name": "followup.due — upcoming",
            "event_type": "followup.due",
            "record": {
                "id": "test-lead-021",
                "leadName": "Bob Williams",
                "task": "Schedule demo",
                "due_date": (datetime.now(timezone.utc) + timedelta(days=2)).isoformat(),
            },
            "task_id": "verify-ops-002",
            "expect": {"action_taken": "followup_processed"},
        },
    ],
    "seo_agent": [
        {
            "name": "seo.keyword_analysis",
            "event_type": "seo.keyword_analysis",
            "record": {
                "keyword": "AI sales automation",
                "industry": "technology",
                "competitors": ["competitor_a.com", "competitor_b.com"],
            },
            "task_id": "verify-seo-001",
            "expect": {"action_taken": "keyword_analysis_complete"},
        },
        {
            "name": "seo.content_optimization",
            "event_type": "seo.content_optimization",
            "record": {
                "url": "https://example.com/blog/ai-sales",
                "keyword": "AI sales software",
                "industry": "SaaS",
            },
            "task_id": "verify-seo-002",
            "expect": {"action_taken": "content_optimization_complete"},
        },
    ],
    "geo_agent": [
        {
            "name": "geo.local_seo",
            "event_type": "geo.local_seo",
            "record": {
                "location": "San Francisco",
                "business_type": "restaurant",
            },
            "task_id": "verify-geo-001",
            "expect": {"action_taken": "local_seo_analysis_complete"},
        },
        {
            "name": "geo.campaign",
            "event_type": "geo.campaign",
            "record": {
                "location": "Austin",
                "business_type": "coworking space",
                "budget": 5000,
                "duration_days": 30,
            },
            "task_id": "verify-geo-002",
            "expect": {"action_taken": "geo_campaign_planned"},
        },
    ],
    "smart_skills": [
        {
            "name": "ResearchSkill.execute",
            "module": "agents.smart_skills",
            "class": "ResearchSkill",
            "method": "execute",
            "context": {"company": "QuickKitAI", "depth": "quick"},
            "expect": {"success": True},
        },
        {
            "name": "EmailGenerationSkill.execute",
            "module": "agents.smart_skills",
            "class": "EmailGenerationSkill",
            "method": "execute",
            "context": {"intent": "follow_up", "name": "Jane", "company": "Acme"},
            "expect": {"success": True},
        },
        {
            "name": "SEOSkill.execute",
            "module": "agents.smart_skills",
            "class": "SEOSkill",
            "method": "execute",
            "context": {"keyword": "CRM software", "industry": "technology"},
            "expect": {"success": True},
        },
        {
            "name": "GeoSkill.execute",
            "module": "agents.smart_skills",
            "class": "GeoSkill",
            "method": "execute",
            "context": {"location": "New York", "business_type": "coffee shop"},
            "expect": {"success": True},
        },
        {
            "name": "DataAnalysisSkill.execute",
            "module": "agents.smart_skills",
            "class": "DataAnalysisSkill",
            "method": "execute",
            "context": {"dataset": "test_deals", "analysis_type": "pattern"},
            "expect": {"success": True},
        },
        {
            "name": "ReportGenerationSkill.execute",
            "module": "agents.smart_skills",
            "class": "ReportGenerationSkill",
            "method": "execute",
            "context": {"report_type": "custom", "title": "Test Report"},
            "expect": {"success": True},
        },
        {
            "name": "ContentCreationSkill.execute",
            "module": "agents.smart_skills",
            "class": "ContentCreationSkill",
            "method": "execute",
            "context": {"content_type": "blog_post", "topic": "AI Agents"},
            "expect": {"success": True},
        },
        {
            "name": "LeadScoringSkill.execute",
            "module": "agents.smart_skills",
            "class": "LeadScoringSkill",
            "method": "execute",
            "context": {
                "leads": [
                    {"name": "Test Lead", "budget": 50000, "authority": "CEO",
                     "need": "Automation", "timeline": "urgent", "engagement": 5}
                ]
            },
            "expect": {"success": True},
        },
    ],
}


# ═══════════════════════════════════════════════════════════════════════════
# Test Engine
# ═══════════════════════════════════════════════════════════════════════════

class Verifier:
    """Runs test cases and produces structured PASS/FAIL results."""

    def __init__(self):
        self.results: list[dict] = []
        self.start_time = time.time()

    async def test_agent(self, module_path: str, class_name: str,
                          event_type: str, record: dict, task_id: str) -> dict:
        """Import and run a single agent test case."""
        try:
            mod = importlib.import_module(module_path)
            cls = getattr(mod, class_name)
            agent = cls()

            if hasattr(agent, 'handle_event'):
                result = await agent.handle_event(event_type, record, task_id)
            elif hasattr(agent, 'process'):
                result = agent.process(event_type, record, task_id)
                result = {"success": True, **result}
            else:
                return {"success": False, "error": "No handle_event or process method"}

            return result
        except Exception as e:
            return {"success": False, "error": str(e), "_traceback": traceback.format_exc()}

    async def test_skill(self, test: dict) -> dict:
        """Test a skill directly with its execute method."""
        try:
            mod = importlib.import_module(test["module"])
            cls = getattr(mod, test["class"])
            skill = cls()
            result = await skill.execute(test.get("context", {}))
            return {"success": result.get("success", False), **result}
        except Exception as e:
            return {"success": False, "error": str(e), "_traceback": traceback.format_exc()}

    async def run_all(self, agents_filter: Optional[list[str]] = None,
                      test_pipelines: bool = False) -> list[dict]:
        """Run all test cases for matching agents."""
        all_results = []

        for agent_key, tests in TEST_CASES.items():
            if agents_filter and not any(f in agent_key for f in agents_filter):
                continue

            for test in tests:
                test_name = test["name"]
                module_path = test.get("module", f"agents.{agent_key.replace('_agent', '_agent').split('_agent')[0] + '_agent' if agent_key != 'smart_skills' else 'smart_skills'}")

                # Map agent key to module path
                if agent_key == "smart_skills":
                    module_path = "agents.smart_skills"
                elif agent_key == "seo_agent":
                    module_path = "agents.seo_agent"
                elif agent_key == "geo_agent":
                    module_path = "agents.geo_agent"
                elif agent_key == "sales_agent":
                    module_path = "agents.sales_agent"
                elif agent_key == "intel_agent":
                    module_path = "agents.intel_agent"
                elif agent_key == "ops_agent":
                    module_path = "agents.ops_agent"

                # Determine class name
                if agent_key == "smart_skills":
                    class_name = test["class"]
                elif agent_key == "seo_agent":
                    class_name = "SEOAgent"
                elif agent_key == "geo_agent":
                    class_name = "GEOAgent"
                else:
                    # Derive from module
                    parts = agent_key.split("_")
                    class_name = "".join(p.capitalize() for p in parts[:-1]) + "Agent"

                test_start = time.time()

                if agent_key == "smart_skills":
                    result = await self.test_skill(test)
                else:
                    result = await self.test_agent(
                        module_path,
                        class_name,
                        test["event_type"],
                        test["record"],
                        test["task_id"],
                    )

                elapsed_ms = (time.time() - test_start) * 1000

                # Determine pass/fail
                expect = test.get("expect", {})
                passed = True
                failures = []

                if not result.get("success"):
                    passed = False
                    failures.append(f"success=False ({result.get('error', 'unknown error')})")
                else:
                    for key, expected_val in expect.items():
                        actual_val = result.get(key)
                        if actual_val != expected_val:
                            passed = False
                            failures.append(f"{key}: expected {expected_val!r}, got {actual_val!r}")

                test_record = {
                    "agent": agent_key,
                    "test": test_name,
                    "status": "PASS" if passed else "FAIL",
                    "duration_ms": round(elapsed_ms, 2),
                    "expected": expect,
                    "actual_summary": {
                        k: result.get(k) for k in list(expect.keys()) + ["action_taken", "success"]
                        if k in result
                    },
                    "error": result.get("error") if not passed else None,
                    "failures": failures if failures else None,
                    "output_snippet": json.dumps(result, default=str, indent=2)[:500] if not passed else None,
                }
                all_results.append(test_record)

        # Test pipelines if requested
        if test_pipelines:
            try:
                from agent_pipeline import pipeline_registry
                for pipe_name in ["sales_flow", "seo_geo_flow", "intel_report"]:
                    pipe = pipeline_registry.get(pipe_name)
                    if pipe:
                        pipe_start = time.time()
                        try:
                            pipe_result = await pipe.run({
                                "event_type": "lead.created",
                                "record": {
                                    "name": "Pipeline Test Lead",
                                    "email": "test@example.com",
                                    "company": "Test Corp",
                                    "amount": 50000,
                                    "stage": "NEW",
                                },
                            })
                            elapsed = (time.time() - pipe_start) * 1000
                            pipe_passed = pipe_result.get("status") != "failed"
                            all_results.append({
                                "agent": f"pipeline:{pipe_name}",
                                "test": f"full execution",
                                "status": "PASS" if pipe_passed else "FAIL",
                                "duration_ms": round(elapsed, 2),
                                "steps_completed": pipe_result.get("steps_completed", 0),
                                "total_steps": pipe_result.get("total_steps", 0),
                                "error": pipe_result.get("error"),
                            })
                        except Exception as e:
                            all_results.append({
                                "agent": f"pipeline:{pipe_name}",
                                "test": "full execution",
                                "status": "FAIL",
                                "duration_ms": round((time.time() - pipe_start) * 1000, 2),
                                "error": str(e),
                            })
            except Exception as e:
                all_results.append({
                    "agent": "pipeline",
                    "test": "import",
                    "status": "FAIL",
                    "error": str(e),
                })

        self.results = all_results
        return all_results

    def report(self, output_json: bool = False) -> str:
        """Generate a human-readable or JSON report."""
        if not self.results:
            return "No tests run."

        passes = sum(1 for r in self.results if r["status"] == "PASS")
        fails = sum(1 for r in self.results if r["status"] == "FAIL")
        total = len(self.results)
        total_time = (time.time() - self.start_time) * 1000

        if output_json:
            return json.dumps({
                "summary": {
                    "total": total,
                    "passed": passes,
                    "failed": fails,
                    "pass_rate": f"{passes / max(total, 1) * 100:.1f}%",
                    "total_time_ms": round(total_time, 2),
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                },
                "results": self.results,
            }, indent=2, default=str)

        # Build human-readable report
        lines = [
            "╔════════════════════════════════════════════════════╗",
            "║   QuickKitAI — Agent Verification Report          ║",
            "╚════════════════════════════════════════════════════╝",
            "",
            f"Ran {total} tests in {total_time:.0f}ms",
            f"  ✅ PASS: {passes}  |  ❌ FAIL: {fails}  |  Rate: {passes / max(total, 1) * 100:.1f}%",
            "",
        ]

        # Group by agent
        agents = {}
        for r in self.results:
            agents.setdefault(r["agent"], []).append(r)

        for agent_name, agent_results in sorted(agents.items()):
            agent_passes = sum(1 for r in agent_results if r["status"] == "PASS")
            agent_total = len(agent_results)
            agent_status = "✅" if agent_passes == agent_total else "❌"
            lines.append(f"  {agent_status} {agent_name} ({agent_passes}/{agent_total} passed)")

            for r in agent_results:
                icon = "✅" if r["status"] == "PASS" else "❌"
                dur = f"({r['duration_ms']:.0f}ms)" if "duration_ms" in r else ""
                lines.append(f"    {icon} {r['test']} {dur}")
                if r["status"] == "FAIL" and r.get("error"):
                    lines.append(f"       └─ Error: {r['error'][:200]}")

            lines.append("")

        # Summary line
        overall_status = "✅ ALL TESTS PASSED" if fails == 0 else f"❌ {fails} TEST(S) FAILED"
        lines.append(f"  {'=' * 48}")
        lines.append(f"  {overall_status}")
        lines.append(f"  {'=' * 48}")

        return "\n".join(lines)


# ═══════════════════════════════════════════════════════════════════════════
# CLI
# ═══════════════════════════════════════════════════════════════════════════

async def main():
    parser = argparse.ArgumentParser(description="QuickKitAI Agent Verification System")
    parser.add_argument("--agent", "-a", help="Run tests for specific agent (keyword match)")
    parser.add_argument("--json", "-j", action="store_true", help="Output JSON")
    parser.add_argument("--pipeline", "-p", action="store_true", help="Include pipeline tests")
    args = parser.parse_args()

    filter_list = [args.agent] if args.agent else None

    verifier = Verifier()
    await verifier.run_all(agents_filter=filter_list, test_pipelines=args.pipeline)
    report = verifier.report(output_json=args.json)

    print(report)

    # Exit code: 0 if all pass, 1 if any fail
    fails = sum(1 for r in verifier.results if r["status"] == "FAIL")
    sys.exit(1 if fails > 0 else 0)


if __name__ == "__main__":
    asyncio.run(main())
