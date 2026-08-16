"""Smart Skill: langchain - lightweight prompt chaining + tool routing."""
from __future__ import annotations

import copy
import random
import re

import requests

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult
from smart_skills.security import validate_safe_output, redact_secrets
from smart_skills.metrics import record_call


def _zen_complete(prompt: str, model: str = "deepseek-chat") -> dict:
    base = getattr(_zen_complete, "_base", "http://localhost:8001")
    try:
        r = requests.post(
            f"{base.rstrip('/')}/v1/chat/completions",
            json={
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 64,
                "temperature": 0.2,
            },
            timeout=12,
        )
        r.raise_for_status()
        data = r.json()
        text = data["choices"][0]["message"]["content"]
        usage = data.get("usage", {})
        return {"ok": True, "text": text, "usage": usage}
    except Exception as exc:
        return {"ok": False, "text": str(exc), "usage": {}}


class LangChainSkill(SmartSkill):
    metadata = SkillMetadata(
        name="langchain",
        version="1.0.0",
        description="Prompt chaining + conditional routing + tool binding.",
        required_models=["openai/chat"],
    )

    def __init__(self) -> None:
        super().__init__()
        self._tool_registry: dict[str, callable] = {}

    def chain(self, prompts, context=None):
        def _run():
            ctx = copy.deepcopy(context or {})
            trace = []
            for idx, step in enumerate(prompts):
                tmpl = step if isinstance(step, str) else step.get("template", "")
                rendered = self._render(tmpl, ctx)
                if isinstance(step, dict) and step.get("use_llm"):
                    telemetry = _zen_complete(rendered)
                    output = telemetry.get("text", rendered)
                    usage = telemetry.get("usage", {})
                else:
                    output = rendered
                    usage = {}
                ctx.setdefault("_chain_history", []).append(
                    {"step": idx, "rendered": rendered, "output": output}
                )
                trace.append({"step": idx, "output": output})
            return {"trace": trace, "context_keys": sorted(ctx.keys())}

        return self._execute_with_retry("chain", _run)

    def bind_tools(self, tools):
        def _run():
            registry = {}
            for idx, tool in enumerate(tools):
                if callable(tool):
                    registry[f"tool_{idx}"] = tool
                elif isinstance(tool, dict):
                    name = tool.get("name") or f"tool_{idx}"
                    registry[name] = tool.get("func") or (lambda x: x[tool.get("field", "input")])
                else:
                    registry[f"tool_{idx}"] = lambda x, i=idx: x
            self._tool_registry = registry
            return {"tools": list(registry.keys()), "count": len(registry)}

        return self._execute_with_retry("bind_tools", _run)

    def route(self, step, context):
        def _run():
            if not self._tool_registry:
                return {
                    "route_to": step,
                    "tool_called": None,
                    "decision": self._simple_router(step, context or {}),
                }
            candidate = None
            for name, func in self._tool_registry.items():
                try:
                    payload = context if isinstance(context, dict) else {}
                    out = func({"text": str(context), "step": str(step)})
                    candidate = name if out is not None else candidate
                    if candidate:
                        break
                except Exception:
                    continue
            decision = candidate or step
            record_call(skill=self.metadata.name, action="route", success=True)
            return {"route_to": decision, "tool_called": candidate, "decision": decision}

        return self._execute_with_retry("route", _run)

    @staticmethod
    def _render(tmpl: str, context: dict) -> str:
        pattern = re.compile(r"{{\s*([a-zA-Z0-9_]+)\s*}}")
        def replacer(m):
            key = m.group(1)
            if key in context:
                return str(context[key])
            inner = context.get("_chain_history", [])
            if inner:
                last = inner[-1].get("output")
                if last:
                    return str(last)
            return m.group(0)
        return pattern.sub(replacer, tmpl)

    @staticmethod
    def _simple_router(step: str, context: dict) -> str:
        text = " ".join(str(v) for v in context.values())
        if any(t in text.lower() for t in ("error", "fail", "exception")):
            return "fallback"
        returns = {"fallback", "analyze", "summarize", "ask_user"}
        return step if step in returns else random.choice(list(returns))
