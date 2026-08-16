"""Smart Skill: promptfoo.

Prompt testing with simple assertions: contains/does_not_contain/min_tokens.
No heavy prompt-testing framework install required.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult


class PromptfooSkill(SmartSkill):
    metadata = SkillMetadata(
        name="promptfoo",
        version="2.0.0",
        description="Prompt testing/assertions with pure Python execution",
        capabilities=["prompt", "testing", "assertions"],
        dependencies=[],
    )

    def __init__(self) -> None:
        super().__init__()
        self._suites: Dict[str, List[Dict[str, Any]]] = {}

    def add_test(self, suite: str, prompt: str, expected) -> SkillResult:
        """Add a test to a named suite."""
        def _op() -> Dict[str, Any]:
            key = str(suite)
            if key not in self._suites:
                self._suites[key] = []
            if isinstance(expected, dict):
                exp = dict(expected)
            elif isinstance(expected, str):
                exp = {"contains": expected}
            else:
                exp = {}
            item = {
                "prompt": str(prompt),
                "expected": exp,
                "result": None,
                "passed": False,
            }
            self._suites[key].append(item)
            return {"suite": key, "tests": len(self._suites[key])}

        return self._execute_with_retry("add_test", _op)

    def run_suite(self, suite: str) -> SkillResult:
        """Execute all assertions in a suite."""
        tests = list(self._suites.get(str(suite), []))
        passed = 0
        failed = 0
        details = []
        for test in tests:
            case = self._evaluate(test)
            test["result"] = case
            test["passed"] = bool(case.get("passed"))
            if test["passed"]:
                passed += 1
            else:
                failed += 1
            details.append(case)
        results = {
            "suite": str(suite),
            "total": len(tests),
            "passed": passed,
            "failed": failed,
            "details": details,
        }
        return self._execute_now("run_suite", lambda: results)

    def results(self, suite: str) -> SkillResult:
        """Return last evaluation details without rerunning."""

        def _op() -> Dict[str, Any]:
            tests = list(self._suites.get(str(suite), []))
            summary = {
                "suite": str(suite),
                "total": len(tests),
                "passed": sum(1 for t in tests if t.get("passed")),
                "failed": sum(1 for t in tests if not t.get("passed")),
                "tests": [
                    {
                        "prompt": t.get("prompt"),
                        "passed": t.get("passed"),
                        "result": t.get("result"),
                    }
                    for t in tests
                ],
            }
            return summary

        return self._execute_with_retry("results", _op)

    def _evaluate(self, test: Dict[str, Any]) -> Dict[str, Any]:
        prompt = str(test.get("prompt", ""))
        expected = dict(test.get("expected") or {})
        result: Dict[str, Any] = {"prompt": prompt[:80], "checks": []}
        text = prompt

        if "contains" in expected and str(expected["contains"]) in text:
            result["checks"].append({"pass": True, "rule": "contains", "expected": expected["contains"]})

        if "does_not_contain" in expected and str(expected["does_not_contain"]) not in text:
            result["checks"].append({"pass": True, "rule": "does_not_contain", "expected": expected["does_not_contain"]})

        if "min_tokens" in expected:
            tokens = len(re.findall(r"\w+", text))
            ok = tokens >= int(expected["min_tokens"])
            result["checks"].append({"pass": ok, "rule": "min_tokens", "expected": expected["min_tokens"], "actual": tokens})

        result["passed"] = all(c.get("pass") for c in result["checks"]) if result["checks"] else True
        return result
