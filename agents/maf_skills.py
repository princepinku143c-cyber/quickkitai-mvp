"""
QuickKitAI — MAF-derived Smart Skills
Implements MAF concepts as local Smart Skills without external agent_framework dependency.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any

# Reuse local LLM caller if available
try:
    from smart_skills import _call_llm  # type: ignore
except Exception:
    def _call_llm(prompt: str, model: str = "deepseek-v4-flash-free") -> str:
        return f"[mock] {prompt[:120]}..."


OPENCODE_BASE = os.environ.get(
    "OPENCODE_BASE_URL", "https://opencode.ai/zen/v1"
)
OPENCODE_MODEL = os.environ.get("OPENCODE_MODEL", "deepseek-v4-flash-free")


# ---------------------------------------------------------------------------
# Shared skill base
# ---------------------------------------------------------------------------

@dataclass
class SkillResult:
    skill: str
    status: str
    output: Any
    error: str | None = None


class BaseSkill:
    name: str = "base"
    description: str = ""

    def run(self, context: dict) -> SkillResult:
        raise NotImplementedError


# ---------------------------------------------------------------------------
# MAF-style skill: HierarchicalTeam
# ---------------------------------------------------------------------------

class HierarchicalTeamSkill(BaseSkill):
    name = "hierarchical_team"
    description = "Split work into manager -> worker handoffs with structured delegation."

    def _build_prompt(self, context: dict) -> str:
        return (
            "Act as a Hierarchical Team Manager. "
            "Break the following task into manager-level plan and worker-level subtasks. "
            "Return JSON with keys: plan, subtasks array. "
            f"Context: {json.dumps(context, ensure_ascii=False)[:3000]}"
        )

    def run(self, context: dict) -> SkillResult:
        prompt = self._build_prompt(context)
        text = _call_llm(prompt)
        try:
            # best-effort parse
            start = text.find("{")
            end = text.rfind("}")
            data = json.loads(text[start:end + 1]) if start != -1 and end != -1 else {"raw": text}
        except Exception:
            data = {"raw": text}
        return SkillResult(skill=self.name, status="ok", output=data)


# ---------------------------------------------------------------------------
# MAF-style skill: Orchestrator
# ---------------------------------------------------------------------------

class OrchestratorSkill(BaseSkill):
    name = "orchestrator"
    description = "Plan and route tasks across multiple worker skills with retries."

    def _build_prompt(self, context: dict) -> str:
        return (
            "Act as an Orchestrator. Given the goal and available skills, produce a JSON plan: "
            "{'steps': [{'skill': str, 'args': dict, 'retries': int}]} "
            f"Goal: {context.get('goal', '')} "
            f"Available skills: {', '.join(context.get('skills', []))}"
        )

    def run(self, context: dict) -> SkillResult:
        prompt = self._build_prompt(context)
        text = _call_llm(prompt)
        try:
            start = text.find("{")
            end = text.rfind("}")
            data = json.loads(text[start:end + 1]) if start != -1 and end != -1 else {"raw": text}
        except Exception:
            data = {"raw": text}
        return SkillResult(skill=self.name, status="ok", output=data)


# ---------------------------------------------------------------------------
# MAF-style skill: Plugin
# ---------------------------------------------------------------------------

class PluginSkill(BaseSkill):
    name = "plugin"
    description = "Extend workflow with reusable plugin steps such as formatting, routing, logging."

    def run(self, context: dict) -> SkillResult:
        plugin = context.get("plugin", "unknown")
        action = context.get("action", "format")
        return SkillResult(
            skill=self.name,
            status="ok",
            output={"plugin": plugin, "action": action, "result": "plugin_executed"},
        )


# ---------------------------------------------------------------------------
# MAF-style skill: GroupChat
# ---------------------------------------------------------------------------

class GroupChatSkill(BaseSkill):
    name = "group_chat"
    description = "Simulate multi-agent group chat for ideation and review."

    def _build_prompt(self, context: dict) -> str:
        participants = context.get("participants", ["Sales", "Ops", "Intel"])
        topic = context.get("topic", "business growth")
        return (
            f"Simulate a concise group chat among {participants} about: {topic}. "
            "Return JSON list of messages with keys: speaker, message. Max 6 messages."
        )

    def run(self, context: dict) -> SkillResult:
        prompt = self._build_prompt(context)
        text = _call_llm(prompt)
        try:
            start = text.find("[")
            end = text.rfind("]")
            data = json.loads(text[start:end + 1]) if start != -1 and end != -1 else {"raw": text}
        except Exception:
            data = {"raw": text}
        return SkillResult(skill=self.name, status="ok", output=data)


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

SKILLS: dict[str, BaseSkill] = {
    HierarchicalTeamSkill.name: HierarchicalTeamSkill(),
    OrchestratorSkill.name: OrchestratorSkill(),
    PluginSkill.name: PluginSkill(),
    GroupChatSkill.name: GroupChatSkill(),
}


def run_skill(name: str, context: dict | None = None) -> SkillResult:
    skill = SKILLS.get(name)
    if not skill:
        return SkillResult(skill=name, status="error", output=None, error="Unknown skill")
    return skill.run(context or {})
