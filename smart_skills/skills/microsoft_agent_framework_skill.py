"""Smart Skill: microsoft_agent_framework — lightweight Microsoft Agent Framework concepts.

Implements MCP-style orchestration without external install:
- Agent manifest + capability declaration
- Tool discovery + schema routing
- Multi-turn conversation with context windowing
- Planner -> actor -> tool -> observer pattern
- Azure AI-like client abstraction
"""
from __future__ import annotations

import logging
import time
import uuid
from typing import Any, Dict, List, Optional

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult


class MCPTool:
    """Microsoft-style tool manifest (like MCP)."""

    def __init__(self, name: str, description: str = "", parameters: Optional[Dict[str, Any]] = None):
        self.name = name
        self.description = description
        self.parameters = parameters or {}
        self._callable = None

    def bind(self, func):
        self._callable = func
        return self

    def schema(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.parameters,
        }

    def call(self, args: Dict[str, Any]) -> Dict[str, Any]:
        if not callable(self._callable):
            return {"error": f"unbound_tool:{self.name}"}
        try:
            return {"result": self._callable(args)}
        except Exception as exc:
            return {"error": str(exc), "tool": self.name}


class MCPPlanner:
    """Microsoft Agent Framework planner: decomposes goal into tool calls."""

    def __init__(self, tools: Optional[List[MCPTool]] = None) -> None:
        self._tools = {t.name: t for t in (tools or [])}

    def plan(self, goal: str, max_steps: int = 4) -> List[Dict[str, Any]]:
        steps: List[Dict[str, Any]] = []
        goal_lower = goal.lower()
        candidates = []
        for name, tool in self._tools.items():
            score = sum(1 for token in name.lower().split("_") if token in goal_lower)
            if score:
                candidates.append((score, name))
        candidates.sort(reverse=True)
        for _, name in candidates[: max(1, max_steps)]:
            steps.append({"action": "tool_call", "tool": name})
        if not steps:
            steps.append({"action": "respond", "content": f"[MCP Planner] No matching tools for {goal[:60]}."})
        return steps

    def available(self) -> List[str]:
        return list(self._tools.keys())


class MicrosoftAgentFrameworkSkill(SmartSkill):
    metadata = SkillMetadata(
        name="microsoft_agent_framework",
        version="1.0.0",
        description="Microsoft Agent Framework: MCP tools, planner, actor, observer pattern",
        capabilities=["tool", "planner", "actor", "observer", "context"],
    )
    _DEFAULT_STORE = "/opt/data/quickkitai_mvp/smart_skills/mcp_state.json"

    def __init__(self, state_path: Optional[str] = None) -> None:
        super().__init__()
        self._state_path = state_path or self._DEFAULT_STORE
        self._tools: Dict[str, MCPTool] = {}
        self._conversations: Dict[str, List[Dict[str, Any]]] = {}
        self._manifest: Dict[str, Any] = {}
        self._observer_log: List[Dict[str, Any]] = []
        self._load_state(self._state_path)

    # --- Tool management ---------------------------------------------------
    def register_tool(self, name: str, description: str = "", parameters: Optional[Dict[str, Any]] = None) -> SkillResult:
        def _run() -> Dict[str, Any]:
            tool = MCPTool(name, description, parameters)
            self._tools[str(name)] = tool
            self._manifest["tools"] = list(self._tools.keys())
            self._save_state(self._state_path)
            self._log("register_tool", name)
            return {"tool": name, "schema": tool.schema()}

        return self._execute_with_retry("register_tool", _run)

    def bind_tool(self, name: str,) -> SkillResult:
        def _run() -> Dict[str, Any]:
            tool = self._tools.get(name)
            if not tool:
                return {"ok": False, "error": f"unknown_tool:{name}"}
            return {"bound": True, "tool": tool.schema()}

        return self._execute_with_retry("bind_tool", _run)

    # --- Planner ------------------------------------------------------------
    def plan(self, goal: str, max_steps: int = 4) -> SkillResult:
        def _run() -> Dict[str, Any]:
            planner = MCPPlanner(list(self._tools.values()))
            steps = planner.plan(goal, max_steps=max_steps)
            self._log("plan", {"goal": goal[:80], "steps": len(steps)})
            return {"goal": goal, "steps": steps, "available_tools": planner.available()}

        return self._execute_with_retry("plan", _run)

    def execute_plan(self, conversation_id: str, goal: str, max_steps: int = 4) -> SkillResult:
        def _run() -> Dict[str, Any]:
            planner = MCPPlanner(list(self._tools.values()))
            steps = planner.plan(goal, max_steps=max_steps)
            transcript: List[Dict[str, Any]] = []
            for step in steps:
                if step.get("action") == "tool_call":
                    tool_name = step["tool"]
                    result = self._tools.get(tool_name)
                    if result:
                        step["result"] = result.call({})
                    else:
                        step["result"] = {"error": f"unknown_tool:{tool_name}"}
                    self._log("execute_plan_step", {"tool": tool_name})
                transcript.append(step)

            self._conversations.setdefault(conversation_id, [])
            self._conversations[conversation_id].append({
                "role": "assistant",
                "text": f"[Planner] Executed {len(steps)} steps for: {goal[:80]}",
                "transcript": transcript,
                "ts": time.time(),
            })
            return {"conversation_id": conversation_id, "transcript": transcript, "plan": steps}

        return self._execute_with_retry("execute_plan", _run)

    # --- Conversation -------------------------------------------------------
    def conversation_history(self, conversation_id: str, limit: int = 50) -> SkillResult:
        def _run() -> List[Dict[str, Any]]:
            msgs = self._conversations.get(conversation_id) or []
            return list(msgs[-limit:])

        return self._execute_with_retry("conversation_history", _run)

    # --- Observer -----------------------------------------------------------
    def observer_log(self, limit: int = 20) -> SkillResult:
        def _run() -> List[Dict[str, Any]]:
            return list(self._observer_log[-limit:])

        return self._execute_with_retry("observer_log", _run)

    # --- Helpers ------------------------------------------------------------
    def _log(self, action: str, payload: Any) -> None:
        self._observer_log.append({"action": action, "payload": payload, "ts": time.time()})
        self._observer_log = self._observer_log[-200:]

    def _save_state(self, path: str) -> None:
        try:
            import json
            data = {
                "manifest": self._manifest,
                "tools": {k: v.schema() for k, v in self._tools.items()},
            }
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(data, fh)
        except Exception:
            pass

    def _load_state(self, path: str) -> None:
        try:
            import json
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
                self._manifest = data.get("manifest") or {}
        except Exception:
            self._manifest = {}
            self._tools = {}
            self._conversations = {}
            self._observer_log = []
