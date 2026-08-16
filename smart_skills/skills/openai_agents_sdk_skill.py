"""Smart Skill: openai_agents_sdk - agent registry + orchestration without external SDK."""
from __future__ import annotations

import logging
import threading
from typing import Any, Dict, List, Optional

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult

try:
    import structlog  # type: ignore
    log = structlog.get_logger("openai_agents_sdk_skill")
except Exception:  # pragma: no cover
    log = logging.getLogger("openai_agents_sdk_skill")


class AgentRegistry:
    def __init__(self) -> None:
        self._agents: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()

    def register(self, name: str, instructions: str = "", tools: Optional[List[str]] = None) -> Dict[str, Any]:
        with self._lock:
            self._agents[name] = {
                "name": name,
                "instructions": instructions,
                "tools": tools or [],
                "handoffs": [],
            }
            return self._agents[name]

    def get(self, name: str) -> Dict[str, Any]:
        with self._lock:
            return self._agents.get(name) or {}

    def list_agents(self) -> List[str]:
        with self._lock:
            return list(self._agents.keys())

    def add_handoff(self, source: str, target: str) -> None:
        with self._lock:
            entry = self._agents.setdefault(source, {"name": source, "instructions": "", "tools": [], "handoffs": []})
            entry.setdefault("handoffs", [])
            if target not in entry["handoffs"]:
                entry["handoffs"].append(target)


DEFAULT_REGISTRY = AgentRegistry()


class OpenAIAgentsSDKSkill(SmartSkill):
    metadata = SkillMetadata(
        name="openai_agents_sdk",
        version="1.0.0",
        description="Agent registry, handoffs, and orchestration without external SDK.",
        capabilities=["register", "handoff", "run_handoff_chain"],
    )

    def __init__(self, registry: Optional[AgentRegistry] = None) -> None:
        super().__init__()
        self.registry = registry or DEFAULT_REGISTRY

    def register_agent(self, name: str, instructions: str = "", tools: Optional[List[str]] = None) -> SkillResult:
        def _run() -> Dict[str, Any]:
            entry = self.registry.register(name, instructions=instructions, tools=tools)
            return {"registered": name, "entry": entry}

        return self._execute_with_retry("register", _run)

    def handoff(self, source: str, target: str, message: str = "") -> SkillResult:
        def _run() -> Dict[str, Any]:
            self.registry.add_handoff(source, target)
            return {"source": source, "target": target, "message": message, "status": "handed_off"}

        return self._execute_with_retry("handoff", _run)

    def run_handoff_chain(self, path: List[str]) -> SkillResult:
        def _run() -> Dict[str, Any]:
            results = []
            seen = {}
            for idx in range(len(path) - 1):
                src, tgt = path[idx], path[idx + 1]
                seen_count = seen.get((src, tgt), 0)
                if seen_count >= 1:
                    raise ValueError(f"Repeated handoff step: {src} -> {tgt}")
                seen[(src, tgt)] = seen_count + 1
                src_entry = self.registry.get(src)
                tgt_entry = self.registry.get(tgt)
                results.append({
                    "step": idx + 1,
                    "source": src,
                    "target": tgt,
                    "source_info": src_entry,
                    "target_info": tgt_entry,
                })
            return {"path": path, "nodes_visited": len(path), "steps": results}

        return self._execute_with_retry("run_handoff_chain", _run)
