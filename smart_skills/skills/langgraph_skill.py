"""Smart Skill: langgraph - lightweight state machine graph execution."""
from __future__ import annotations

import copy
from collections import deque
from typing import Any, Callable, Dict, List

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult
from smart_skills.security import validate_safe_output, redact_secrets
from smart_skills.metrics import record_call


class LangGraphSkill(SmartSkill):
    metadata = SkillMetadata(
        name="langgraph",
        version="1.0.0",
        description="Nodes, edges, state machine execution",
        required_models=["openai/chat"],
    )

    def __init__(self) -> None:
        super().__init__()
        self._nodes: dict[str, callable] = {}
        self._edges: dict[str, list] = {}

    def add_node(self, name, handler):
        def _run():
            if not callable(handler):
                raise TypeError("handler must be callable")
            self._nodes[name] = handler
            return {"node": name, "nodes": list(self._nodes.keys())}

        return self._execute_with_retry("add_node", _run)

    def add_edge(self, src, dst):
        def _run():
            if src not in self._nodes and src not in self._edges:
                raise ValueError(f"Unknown source node: {src}")
            self._edges.setdefault(src, [])
            if dst not in self._edges[src]:
                self._edges[src].append(dst)
            return {"edge": f"{src}->{dst}", "neighbors": {src: self._edges[src]}}

        return self._execute_with_retry("add_edge", _run)

    def run(self, initial_state):
        def _run():
            state = copy.deepcopy(initial_state) if initial_state else {}
            start = state.get("start") or state.get("__start__") or next(iter(self._nodes), None)
            if not start:
                return {"error": "no nodes or start node defined", "state": state}
            visited = []
            q = deque([start])
            visited_set = {start}
            while q:
                current = q.popleft()
                if current not in self._nodes:
                    state[current] = {"error": "missing handler"}
                    continue
                handler = self._nodes[current]
                try:
                    result = handler(state)
                except Exception as exc:
                    result = {"error": str(exc)}
                state[current] = {"result": result, "status": "ok" if "error" not in result else "error"}
                visited.append(current)
                for neighbor in self._edges.get(current, []):
                    if neighbor not in visited_set:
                        visited_set.add(neighbor)
                        q.append(neighbor)
            return {
                "start": start,
                "visited": visited,
                "state_keys": sorted(state.keys()),
                "success": all("error" not in state[n].get("result", {}) for n in visited),
            }

        return self._execute_with_retry("run", _run)
