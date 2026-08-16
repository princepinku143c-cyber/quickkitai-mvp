"""Smart Skill: skill_creation — permanent 15-step guided skill factory.

Use this skill before adding ANY new smart skill. It validates the 15-step process
and produces a new skill scaffold that follows the project's conventions.
"""
from __future__ import annotations

import os
import time
from typing import Any, Dict, List, Optional

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult

STEPS = [
    ("REQUIREMENT", "Fetch exact methods, inputs, outputs from user/spec; no fuzzy scope"),
    ("SELECT_CATEGORY", "Classify: agent|retrieval|eval|safety|tools|memory|observability|experiment|devops|other"),
    ("SKILL_SKELETON", "Create smart_skills/skills/<name>_skill.py inheriting SmartSkill"),
    ("REUSE_HELPERS", "Import security, memory_backend, metrics, config — do NOT reimplement"),
    ("IMPL_METHODS", "Write all requested methods with typed return dicts only"),
    ("SINGLE_OP_WRAPPING", "Wrap each public method body in _run + execute_with_retry/execute_now"),
    ("NO_HEAVY_LIBS", "Forbid pip installs; if needed, use stdlib or ship fallback impl"),
    ("TOOL_REGISTRY", "For tool-style skills, use keyword-matching; document tool schema"),
    ("STATE_RECOMPUTE", "Mutable state methods must recompute derived values, never keep stale caches"),
    ("METRICS_HOOK", "Call record_call(skill=..., action=..., success=...) on real paths"),
    ("ERROR_RETURN", "On failure return typed dict: {ok:False, error:str}; never raise outside skill"),
    ("TEST_ADD", "Add tests in smart_skills/tests/test_remaining_skills.py via parametrize, or dedicated file"),
    ("PYTEST_RUN", "Run pytest smart_skills/tests/ -q; all must pass"),
    ("FIX_BUGS", "Fix failures immediately; rerun until green"),
    ("PACKAGE_UPDATE", "Retar smart_skills/ to smart_skills_rewritten.tar.gz; update PDF report"),
]


class SkillCreationSkill(SmartSkill):
    metadata = SkillMetadata(
        name="skill_creation",
        version="1.0.0",
        description="Permanent 15-step guided factory for new Smart Skills",
        capabilities=["guide", "validate", "scaffold"],
    )

    def __init__(self) -> None:
        super().__init__()
        self._runs: List[Dict[str, Any]] = []

    def checklist(self) -> SkillResult:
        def _run() -> Dict[str, Any]:
            return {
                "steps": [
                    {"step": i + 1, "name": name, "rule": rule}
                    for i, (name, rule) in enumerate(STEPS)
                ],
                "count": len(STEPS),
            }

        return self._execute_with_retry("checklist", _run)

    def validate(self, skill_path: str) -> SkillResult:
        def _run() -> Dict[str, Any]:
            missing = []
            if not os.path.isfile(skill_path):
                return {"valid": False, "missing": [f"missing_file:{skill_path}"]}
            text = open(skill_path, "r", encoding="utf-8").read()
            if "class " not in text:
                missing.append("missing_class")
            if "SmartSkill" not in text:
                missing.append("missing_base_class")
            if "_execute_with_retry" not in text and "_execute_now" not in text:
                missing.append("missing_execution_wrapper")
            return {"valid": not missing, "missing": missing, "skill_path": skill_path}

        return self._execute_with_retry("validate", _run)

    def scaffold(self, skill_name: str, methods: Optional[List[str]] = None) -> SkillResult:
        def _run() -> Dict[str, Any]:
            safe = str(skill_name).strip().lower()
            filename = f"smart_skills/skills/{safe}_skill.py"
            methods = methods or ["run"]
            method_stubs = "\n".join(
                [
                    "    def {}".format(m)
                    + '(self, payload: Dict[str, Any]) -> SkillResult:\n        def _op() -> Dict[str, Any]:\n            return {"ok": True, "skill": safe, "method": "'
                    + m
                    + '"}\n\n        return self._execute_with_retry("'
                    + m
                    + '", _op)\n'
                    for m in methods
                ]
            )
            template = '''"""Smart Skill: {name}."""
from __future__ import annotations

from typing import Any, Dict

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult


class {Cls}Skill(SmartSkill):
    metadata = SkillMetadata(
        name="{name}",
        version="1.0.0",
        description="{name} skill",
        capabilities={methods},
    )

{methods_impl}
'''.format(
                name=safe,
                Cls="".join(part.capitalize() for part in safe.split("_")),
                methods=sorted(methods),
                methods_impl=method_stubs,
            )
            return {
                "skill_name": safe,
                "filename": filename,
                "template": template,
                "note": "Review before saving. Follow 15-step SKILL_CREATION_PROCESS.md.",
            }

        return self._execute_with_retry("scaffold", _run)
