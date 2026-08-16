"""Smart Skill: semantic_kernel - lightweight plugin orchestration + planner."""
from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult


class SemanticKernelSkill(SmartSkill):
    metadata = SkillMetadata(
        name="semantic_kernel",
        version="1.0.0",
        description="Plugin registry, planner, executor",
        requires_models=["openai/chat"],
    )

    def __init__(self) -> None:
        super().__init__()
        self._plugins: Dict[str, Dict[str, Any]] = {}
        self._plans: Dict[str, Dict[str, Any]] = {}

    def register_plugin(self, name: str, skills: Optional[List[str]] = None) -> SkillResult:
        def _op() -> Dict[str, Any]:
            key = str(name)
            self._plugins[key] = {
                "skills": [str(s) for s in (skills or [])],
                "created_at": time.time(),
            }
            return {"plugin": key, "skills": self._plugins[key]["skills"], "plugins": len(self._plugins)}

        return self._execute_with_retry("register_plugin", _op)

    def plan(self, goal: str) -> SkillResult:
        def _op() -> Dict[str, Any]:
            if not self._plugins:
                return {"ok": False, "error": "register plugins before planning"}
            steps = []
            plugin_names = list(self._plugins.keys())
            for idx in range(max(2, len(plugin_names))):
                plugin = plugin_names[idx % len(plugin_names)]
                steps.append({
                    "step": idx + 1,
                    "plugin": plugin,
                    "action": plugin_names[idx % len(plugin_names)],
                    "goal_slice": goal[idx * 10:(idx + 1) * 10 + 10],
                })
            plan_id = f"plan_{int(time.time())}"
            self._plans[plan_id] = {"goal": goal, "steps": steps, "current": 0, "status": "ready"}
            return {"plan_id": plan_id, "steps": steps}

        return self._execute_with_retry("plan", _op)

    def execute_plan(self, plan_id: str) -> SkillResult:
        def _op() -> Dict[str, Any]:
            plan = self._plans.get(plan_id)
            if not plan:
                return {"ok": False, "error": f"unknown plan: {plan_id}"}
            ctx: Dict[str, Any] = {"plan_id": plan_id, "goal": plan["goal"], "step_results": []}
            for step in plan["steps"][plan.get("current", 0):]:
                ctx["step_results"].append({"step": step["step"], "status": "executed"})
            plan["current"] = len(plan["steps"])
            plan["status"] = "completed"
            return ctx

        return self._execute_with_retry("execute_plan", _op)

    def status(self) -> SkillResult:
        def _op() -> Dict[str, Any]:
            return {"plugins": list(self._plugins.keys()), "plans": len(self._plans)}

        return self._execute_with_retry("status", _op)
