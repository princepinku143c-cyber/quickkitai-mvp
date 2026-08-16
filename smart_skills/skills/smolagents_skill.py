"""Smart Skill: smolagents.

Lightweight code/tool agent with keyword-based tool selection, a simple agent loop,
and maximum-step guardrails. No heavy external dependencies.
"""
from __future__ import annotations

import time
from typing import Any, Callable, Dict, List, Optional, Tuple

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult


class SmolAgentsSkill(SmartSkill):
    metadata = SkillMetadata(
        name="smolagents",
        version="2.0.0",
        description="Lightweight code/tool agents with keyword matching",
        capabilities=["tool_use", "agent_loop", "multistep"],
    )

    def __init__(self) -> None:
        super().__init__()
        self._tools: Dict[str, Callable[..., Any]] = {}
        self._running = False
        self._stopped = False

    def register_tool(self, name: str, callable_: Callable[..., Any]) -> SkillResult:
        """Register a callable tool under `name`."""
        def _op() -> Dict[str, Any]:
            self._tools[str(name)] = callable_
            return {"name": name, "done": True}

        return self._execute_now("register_tool", _op)

    def run(self, task: str, max_steps: int = 5) -> SkillResult:
        """Run a very simple agent loop over registered tools using keyword matching."""

        def _op() -> Dict[str, Any]:
            step = 0
            step_results: List[Dict[str, Any]] = []
            self._running = True
            self._stopped = False
            preferred = [name for name in sorted(self._tools) if name.lower() in str(task).lower()]
            tools_order = preferred if preferred else list(self._tools)

            while self._running and step < max(1, int(max_steps)) and not self._stopped:
                tool_name = tools_order[step % len(tools_order)]
                tool = self._tools[tool_name]
                result = tool(task)
                step_results.append({"step": step, "tool": tool_name, "result": result})
                step += 1
                if any(s.get("stop") for s in step_results):
                    break

            self._running = False
            return {
                "task": task[:120],
                "steps": step_results,
                "steps_used": step,
                "tool_count": len(self._tools),
            }

        return self._execute_with_retry("run", _op)

    def stop(self) -> SkillResult:
        """Signal the agent loop to stop on the next step boundary."""
        self._stopped = True
        self._running = False
        return self._execute_now("stop", lambda: {"stopped": True})
