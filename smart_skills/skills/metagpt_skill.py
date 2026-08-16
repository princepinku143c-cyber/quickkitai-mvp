"""Smart Skill: metagpt.

Simple role-state-machine pipeline: PM -> Dev -> QA -> Release with file artifacts.
"""
from __future__ import annotations

import json
import os
import time
from typing import Any, Dict, List, Optional

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult


class MetaGPTSkill(SmartSkill):
    metadata = SkillMetadata(
        name="metagpt",
        version="2.0.0",
        description="Software workflow orchestration with roles and file artifacts",
        capabilities=["workflow", "pipeline", "roles"],
    )

    def __init__(self) -> None:
        super().__init__()
        self._roles: Dict[str, Dict[str, Any]] = {}
        self._order = ["PM", "Dev", "QA", "Release"]
        self._state: Dict[str, Any] = {
            "current_role": None,
            "role_index": -1,
            "history": [],
            "artifacts": [],
            "goal": "",
        }

    def add_role(self, name: str, tasks: List[str]) -> SkillResult:
        """Register a role and its task list."""

        def _op() -> Dict[str, Any]:
            self._roles[str(name)] = {"name": str(name), "tasks": list(tasks)}
            return {"role": name, "task_count": len(tasks)}

        return self._execute_with_retry("add_role", _op)

    def run_pipeline(self, goal: str) -> SkillResult:
        """Run the pipeline end-to-end for `goal`, advancing through default roles."""

        def _op() -> Dict[str, Any]:
            self._state = {
                "current_role": None,
                "role_index": -1,
                "history": [],
                "artifacts": [],
                "goal": str(goal),
            }
            has_pm = "PM" in self._roles
            has_dev = "Dev" in self._roles
            has_qa = "QA" in self._roles
            has_release = "Release" in self._roles

            if has_pm:
                self._advance_state("PM", [f"Plan goal: {goal}"], artifact="plan.md")
            if has_dev:
                self._advance_state("Dev", [f"Implement plan: {goal}"], artifact="implementation.py")
            if has_qa:
                self._advance_state("QA", [f"Test implementation: {goal}"], artifact="qa_report.md")
            if has_release:
                self._advance_state("Release", [f"Release implementation: {goal}"], artifact="release_notes.md")
            return self._state

        return self._execute_with_retry("run_pipeline", _op)

    def next_role(self) -> SkillResult:
        """Advance to the next defined role in default order."""

        def _op() -> Dict[str, Any]:
            current = self._state.get("current_role")
            try:
                idx = self._order.index(str(current))
            except ValueError:
                idx = -1
            candidates = [r for r in self._order if r in self._roles]
            next_idx = idx + 1
            chosen = None
            for r in candidates:
                if self._order.index(r) > idx:
                    chosen = r
                    break
            if chosen:
                self._state["current_role"] = chosen
                self._state["role_index"] = self._order.index(chosen)
                return {"current_role": chosen, "role_index": self._state["role_index"]}
            return self._state

        return self._execute_with_retry("next_role", _op)

    def _advance_state(self, role: str, tasks: List[str], artifact: str = "") -> None:
        self._state["current_role"] = role
        self._state["role_index"] = self._order.index(role)
        self._state["history"].append({
            "role": role,
            "tasks": tasks,
            "timestamp": time.time(),
        })
        if artifact:
            self._state["artifacts"].append({
                "role": role,
                "file": artifact,
                "content": "\n".join(tasks),
            })
