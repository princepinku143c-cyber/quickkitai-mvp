"""Smart Skill: autogen - lightweight multi-agent conversation."""
from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult


class AutoGenSkill(SmartSkill):
    metadata = SkillMetadata(
        name="autogen",
        version="1.0.0",
        description="Multi-agent registry, message passing, conversation loop",
        requires_models=["openai/chat"],
    )

    def __init__(self) -> None:
        super().__init__()
        self._agents: Dict[str, Dict[str, Any]] = {}
        self._messages: List[Dict[str, Any]] = []
        self._files: Dict[str, str] = {}

    def register_agent(self, name: str, persona: str = "") -> SkillResult:
        def _op() -> Dict[str, Any]:
            key = str(name)
            self._agents[key] = {
                "persona": str(persona),
                "created_at": time.time(),
                "message_count": 0,
            }
            return {"agent": key, "total_registered": len(self._agents)}

        return self._execute_with_retry("register_agent", _op)

    def send_message(self, from_: str, to_: str, text: str) -> SkillResult:
        def _op() -> Dict[str, Any]:
            if from_ not in self._agents or to_ not in self._agents:
                return {"ok": False, "error": "sender or receiver not registered"}
            msg = {
                "id": len(self._messages) + 1,
                "from": from_,
                "to": to_,
                "text": str(text),
                "ts": time.time(),
            }
            self._messages.append(msg)
            self._agents[to_]["message_count"] += 1
            return msg

        return self._execute_with_retry("send_message", _op)

    def run_conversation(self, topic: str, max_turns: int = 6) -> SkillResult:
        def _op() -> Dict[str, Any]:
            if len(self._agents) < 2:
                return {"ok": False, "error": "register at least 2 agents"}
            names = list(self._agents.keys())
            transcript: List[Dict[str, Any]] = []
            carrier = names[0]
            for turn in range(int(max_turns)):
                receiver = names[(turn + 1) % len(names)]
                out = {
                    "id": len(self._messages) + 1,
                    "from": carrier,
                    "to": receiver,
                    "text": f"{carrier} on '{topic}' turn {turn + 1}",
                    "ts": time.time(),
                }
                self._messages.append(out)
                transcript.append(out)
                carrier = receiver
            return {"topic": topic, "turns": len(transcript), "transcript": transcript[-5:]}

        return self._execute_with_retry("run_conversation", _op)

    def status(self) -> SkillResult:
        def _op() -> Dict[str, Any]:
            return {
                "registered_agents": list(self._agents.keys()),
                "message_count": len(self._messages),
            }

        return self._execute_with_retry("status", _op)
