"""Smart Skill: anthropic - tool schema registry + thinking trace + lightweight selection heuristic."""
from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult

try:
    import structlog  # type: ignore
    log = structlog.get_logger("anthropic_skill")
except Exception:  # pragma: no cover
    log = logging.getLogger("anthropic_skill")


class ToolSchemaRegistry:
    def __init__(self) -> None:
        self._schemas: Dict[str, Dict[str, Any]] = {}

    def register(self, name: str, schema: Dict[str, Any], description: str = "") -> Dict[str, Any]:
        item = {"name": name, "schema": schema, "description": description}
        self._schemas[name] = item
        return item

    def get(self, name: str) -> Dict[str, Any]:
        return self._schemas.get(name) or {}

    def names(self) -> List[str]:
        return list(self._schemas.keys())


_DEFAULT_REGISTRY = ToolSchemaRegistry()


class AnthropicSkill(SmartSkill):
    metadata = SkillMetadata(
        name="anthropic",
        version="1.0.0",
        description="Claude-style tool use and extended thinking traces with lightweight tool selection.",
        capabilities=["think", "use_tool", "register_tool", "list_tools"],
    )

    def __init__(self, registry: Optional[ToolSchemaRegistry] = None) -> None:
        super().__init__()
        self.registry = registry or _DEFAULT_REGISTRY
        self._thinking_log: List[Dict[str, Any]] = []

    def think(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> SkillResult:
        def _run() -> Dict[str, Any]:
            trace = self._think_trace(prompt, context=context)
            self._thinking_log.append(trace)
            return trace

        return self._execute_with_retry("think", _run)

    def use_tool(self, tool: str, args: Dict[str, Any]) -> SkillResult:
        def _run() -> Dict[str, Any]:
            schema = self.registry.get(tool)
            if not schema:
                return {"tool": tool, "status": "unknown_tool", "args": args}
            required = schema.get("schema", {}).get("required", [])
            missing = [key for key in required if key not in (args or {})]
            if missing:
                return {"tool": tool, "status": "missing_args", "missing": missing, "args": args}
            return {
                "tool": tool,
                "status": "selected",
                "selection_reason": "heuristic_match",
                "args": args,
                "schema_name": schema.get("name"),
            }

        return self._execute_with_retry("use_tool", _run)

    def register_tool(self, name: str, schema: Dict[str, Any], description: str = "") -> SkillResult:
        def _run() -> Dict[str, Any]:
            item = self.registry.register(name, schema=schema, description=description)
            return {"registered": item}

        return self._execute_with_retry("register_tool", _run)

    def list_tools(self) -> SkillResult:
        def _run() -> Dict[str, Any]:
            return {"tools": self.registry.names()}

        return self._execute_with_retry("list_tools", _run)

    def _think_trace(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        # lightweight selection heuristic: choose first tool whose description or schema mentions words in prompt.
        candidates = []
        for name in self.registry.names():
            schema = self.registry.get(name)
            blob = " ".join([name, schema.get("description", ""), str(schema.get("schema", {}))]).lower()
            score = sum(1 for token in re.findall(r"[a-z0-9]+", prompt.lower()) if token in blob)
            candidates.append((score, name))
        candidates.sort(reverse=True)
        best_tool = candidates[0][1] if candidates else None
        trace = {
            "prompt": prompt,
            "context_keys": list((context or {}).keys()),
            "best_tool": best_tool,
            "tool_candidates": candidates[:5],
        }
        log.info("anthropic.think", best_tool=best_tool, candidates=len(candidates))
        return trace
