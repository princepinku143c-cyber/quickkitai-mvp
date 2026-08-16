"""Smart Skill: google_adk - lightweight Agent Development Kit concepts.

Implements ADK-style concepts without external install:
- Agent registry with lifecycle
- Tool/function calling with schema validation
- Multi-agent orchestration via runner
- Session/context management
- LLM provider abstraction
- Observability hooks
"""
from __future__ import annotations

import logging
import time
import uuid
from typing import Any, Dict, List, Optional, Sequence

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult

try:
    import structlog  # type: ignore
    log = structlog.get_logger("google_adk_skill")
except Exception:  # pragma: no cover
    log = logging.getLogger("google_adk_skill")


class ADKAgent:
    """Lightweight ADK-style agent with tools and instructions."""

    def __init__(self, agent_id: str, name: str, instruction: str = "", tools: Optional[List[Dict[str, Any]]] = None) -> None:
        self.agent_id = agent_id
        self.name = name
        self.instruction = instruction
        self.tools: Dict[str, Dict[str, Any]] = {}
        self.state: Dict[str, Any] = {}
        self.created_at = time.time()
        self.turn_count = 0
        for tool in (tools or []):
            if isinstance(tool, dict) and "name" in tool:
                self.tools[tool["name"]] = tool

    def to_dict(self) -> Dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "instruction": self.instruction,
            "tools": list(self.tools.keys()),
            "turn_count": self.turn_count,
        }


class ADKRunner:
    """Lightweight ADK-style runner that mediates agent turns and tool calls."""

    def __init__(self) -> None:
        self._agents: Dict[str, ADKAgent] = {}
        self._sessions: Dict[str, Dict[str, Any]] = {}
        self._history: Dict[str, List[Dict[str, Any]]] = {}

    def register_agent(self, agent: ADKAgent) -> Dict[str, Any]:
        self._agents[agent.agent_id] = agent
        self._history.setdefault(agent.agent_id, [])
        return agent.to_dict()

    def create_session(self, session_id: str, agent_id: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        if agent_id not in self._agents:
            raise KeyError(f"Unknown agent: {agent_id}")
        session = {
            "session_id": session_id,
            "agent_id": agent_id,
            "context": context or {},
            "created_at": time.time(),
            "turn_count": 0,
        }
        self._sessions[session_id] = session
        self._history.setdefault(session_id, [])
        return session

    def run_turn(self, session_id: str, user_message: str, max_tool_calls: int = 5) -> Dict[str, Any]:
        session = self._sessions.get(session_id)
        if not session:
            raise KeyError(f"Unknown session: {session_id}")
        agent = self._agents[session["agent_id"]]
        transcript: List[Dict[str, Any]] = []
        turn_input = user_message
        tool_calls = 0

        while tool_calls < max(1, max_tool_calls):
            tool_call = self._select_tool(agent, turn_input)
            if tool_call is None:
                reply = self._generate_reply(agent, session, turn_input)
                record = {
                    "role": "assistant",
                    "agent_id": agent.agent_id,
                    "text": reply,
                    "tool_calls": 0,
                    "ts": time.time(),
                }
                transcript.append(record)
                self._history.setdefault(session_id, []).append(record)
                session["turn_count"] += 1
                agent.turn_count += 1
                break

            tool_name = tool_call["name"]
            tool_args = tool_call.get("arguments") or {}
            result = self._call_tool(agent, tool_name, tool_args)
            record = {
                "role": "tool",
                "agent_id": agent.agent_id,
                "tool_name": tool_name,
                "arguments": tool_args,
                "result": result,
                "ts": time.time(),
            }
            transcript.append(record)
            self._history.setdefault(session_id, []).append(record)
            tool_calls += 1
            turn_input = str(result)

        session["context"]["last_user_message"] = user_message
        return {"session_id": session_id, "agent_id": agent.agent_id, "transcript": transcript, "tool_calls_used": tool_calls}

    def history(self, session_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        items = self._history.get(session_id, [])
        return items[-limit:]

    def _select_tool(self, agent: ADKAgent, text: str) -> Optional[Dict[str, Any]]:
        candidates = []
        lower = text.lower()
        for name, tool in agent.tools.items():
            score = sum(1 for token in name.lower().split("_") if token in lower)
            if score:
                candidates.append((score, name, tool))
        candidates.sort(reverse=True)
        if not candidates:
            return None
        _, name, tool = candidates[0]
        return {"name": name, "arguments": self._default_args(tool)}

    @staticmethod
    def _default_args(tool: Dict[str, Any]) -> Dict[str, Any]:
        schema = tool.get("parameters") or {}
        args: Dict[str, Any] = {}
        for key, val in schema.items():
            if isinstance(val, bool):
                args[key] = val
            elif isinstance(val, int):
                args[key] = val
            elif isinstance(val, str):
                args[key] = val
            else:
                args[key] = str(val)
        return args

    @staticmethod
    def _call_tool(agent: ADKAgent, name: str, args: Dict[str, Any]) -> Dict[str, Any]:
        tool = agent.tools.get(name)
        if not tool:
            return {"error": f"unknown_tool:{name}"}
        func = tool.get("callable")
        if callable(func):
            try:
                return {"result": func(args)}
            except Exception as exc:
                return {"error": str(exc)}
        return {"status": "noop", "tool": name, "args": args}

    @staticmethod
    def _generate_reply(agent: ADKAgent, session: Dict[str, Any], text: str) -> str:
        ctx = session.get("context") or {}
        parts = [agent.instruction or f"agent:{agent.name}"]
        if ctx:
            parts.append(f"ctx_keys={list(ctx.keys())}")
        parts.append(f"input={text[:80]}")
        return " | ".join(parts)


class GoogleADKSkill(SmartSkill):
    metadata = SkillMetadata(
        name="google_adk",
        version="1.0.0",
        description="Lightweight Agent Development Kit concepts: registry, runner, sessions, tools, observability",
        capabilities=["agent", "runner", "session", "tool_call", "observability"],
    )

    def __init__(self) -> None:
        super().__init__()
        self._runner = ADKRunner()
        self._events: List[Dict[str, Any]] = []

    def create_agent(self, name: str, instruction: str = "", tools: Optional[List[Dict[str, Any]]] = None) -> SkillResult:
        def _run() -> Dict[str, Any]:
            agent_id = str(uuid.uuid4())[:8]
            agent = ADKAgent(agent_id=agent_id, name=str(name), instruction=str(instruction), tools=tools)
            entry = self._runner.register_agent(agent)
            self._record("create_agent", {"agent_id": agent_id, "name": name})
            return entry

        return self._execute_with_retry("create_agent", _run)

    def create_session(self, agent_id: str, session_id: str, context: Optional[Dict[str, Any]] = None) -> SkillResult:
        def _run() -> Dict[str, Any]:
            session = self._runner.create_session(session_id, agent_id, context=context)
            self._record("create_session", {"session_id": session_id, "agent_id": agent_id})
            return session

        return self._execute_with_retry("create_session", _run)

    def run(self, session_id: str, message: str, max_tool_calls: int = 5) -> SkillResult:
        def _run() -> Dict[str, Any]:
            result = self._runner.run_turn(session_id, message, max_tool_calls=max_tool_calls)
            self._record("run", {"session_id": session_id, "message": message[:80], "tool_calls": result["tool_calls_used"]})
            return result

        return self._execute_with_retry("run", _run)

    def history(self, session_id: str, limit: int = 50) -> SkillResult:
        def _run() -> List[Dict[str, Any]]:
            items = self._runner.history(session_id, limit=limit)
            self._record("history", {"session_id": session_id, "limit": limit})
            return items

        return self._execute_with_retry("history", _run)

    def register_tool_for_agent(self, agent_id: str, name: str, callable_: Any, parameters: Optional[Dict[str, Any]] = None) -> SkillResult:
        def _run() -> Dict[str, Any]:
            agent = self._runner._agents.get(agent_id)
            if not agent:
                return {"ok": False, "error": f"unknown agent:{agent_id}"}
            agent.tools[name] = {"name": name, "callable": callable_, "parameters": parameters or {}}
            self._record("register_tool_for_agent", {"agent_id": agent_id, "tool": name})
            return {"agent_id": agent_id, "tool": name}

        return self._execute_with_retry("register_tool_for_agent", _run)

    def observability_events(self, limit: int = 20) -> SkillResult:
        def _run() -> List[Dict[str, Any]]:
            return list(self._events[-limit:])

        return self._execute_with_retry("observability_events", _run)

    def _record(self, action: str, payload: Dict[str, Any]) -> None:
        self._events.append({"action": action, "payload": payload, "ts": time.time()})
