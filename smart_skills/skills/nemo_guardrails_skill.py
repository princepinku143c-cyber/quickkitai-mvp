"""Smart Skill: nemo_guardrails - enterprise topic rails and content filters."""
from __future__ import annotations

import os
import re
from typing import Any, Dict, List, Optional, Union

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult
from smart_skills.security import detect_injection, remove_pii


class NeMoGuardrailsSkill(SmartSkill):
    metadata = SkillMetadata(
        name="nemo_guardrails",
        version="1.0.0",
        description="Enterprise topic rails and content filters with input/output enforcement",
        capabilities=["content_filters", "topic_rails", "enterprise_safety"],
        input_schema={"rails_config": "dict", "text": "str"},
        output_schema={"allowed": "bool", "blocked": "bool", "reason": "str", "sanitized": "str"},
    )

    def __init__(self) -> None:
        super().__init__()
        self.stop_topics: List[str] = []
        self.stop_words: List[str] = []
        self.config_path: Optional[str] = None
        self.custom_replacements: Dict[str, str] = {}
        self.input_rails_enabled: bool = True
        self.output_rails_enabled: bool = True

    # Public API required
    def load_rails(self, config_path: Union[str, Dict[str, Any]]) -> Dict[str, Any]:
        def _run() -> Dict[str, Any]:
            if isinstance(config_path, dict):
                cfg = config_path
                self.config_path = None
            else:
                self.config_path = str(config_path)
                cfg = self._load_config_file(self.config_path)

            self.stop_topics = [str(t).lower() for t in cfg.get("stop_topics", [])]
            self.stop_words = [str(w).lower() for w in cfg.get("stop_words", [])]
            self.custom_replacements = {str(k).lower(): str(v) for k, v in cfg.get("replacements", {}).items()}
            self.input_rails_enabled = bool(cfg.get("input_rails_enabled", self.input_rails_enabled))
            self.output_rails_enabled = bool(cfg.get("output_rails_enabled", self.output_rails_enabled))
            return self._rails_summary()

        return self._execute_with_retry("load_rails", _run)

    def check_input(self, text: str) -> Dict[str, Any]:
        def _run() -> Dict[str, Any]:
            if not self.input_rails_enabled:
                return {
                    "allowed": True,
                    "blocked": False,
                    "reason": "",
                    "sanitized": text,
                    "rails": "disabled",
                    "context": "input",
                }
            return self._enforce_rails(text, context="input")

        return self._execute_with_retry("check_input", _run)

    def check_output(self, text: str) -> Dict[str, Any]:
        def _run() -> Dict[str, Any]:
            if not self.output_rails_enabled:
                return {
                    "allowed": True,
                    "blocked": False,
                    "reason": "",
                    "sanitized": text,
                    "rails": "disabled",
                    "context": "output",
                }
            return self._enforce_rails(text, context="output")

        return self._execute_with_retry("check_output", _run)

    def update_rails(self, config: Dict[str, Any]) -> Dict[str, Any]:
        def _run() -> Dict[str, Any]:
            if "stop_topics" in config:
                self.stop_topics = [str(t).lower() for t in config["stop_topics"]]
            if "stop_words" in config:
                self.stop_words = [str(w).lower() for w in config["stop_words"]]
            if "replacements" in config:
                self.custom_replacements = {str(k).lower(): str(v) for k, v in config["replacements"].items()}
            if "input_rails_enabled" in config:
                self.input_rails_enabled = bool(config["input_rails_enabled"])
            if "output_rails_enabled" in config:
                self.output_rails_enabled = bool(config["output_rails_enabled"])
            return self._rails_summary()

        return self._execute_with_retry("update_rails", _run)

    def _enforce_rails(self, text: str, context: str) -> Dict[str, Any]:
        reasons: List[str] = []
        lower_text = text.lower()

        # injection guard first
        if detect_injection(text):
            reasons.append("injection_detected")

        if context == "input":
            # strip PII to avoid policy violations from leaked personal data
            sanitized = remove_pii(text)
        else:
            sanitized = text

        # stop topics are whole phrases/subject checks.
        for topic in self.stop_topics:
            if topic and topic in lower_text:
                reasons.append(f"stop_topic:{topic}")

        # stop words / banned terms -> block but still sanitize text.
        for word in self.stop_words:
            if word and re.search(rf"(?i)\b{re.escape(word)}\b", text):
                reasons.append(f"stop_word:{word}")

        # redaction step for output
        redacted = self._redact_blocked(sanitized)
        blocked = bool(reasons)
        return {
            "allowed": not blocked,
            "blocked": blocked,
            "reason": ";".join(reasons) if reasons else "",
            "sanitized": redacted,
            "rails": "active",
            "context": context,
        }

    def _redact_blocked(self, text: str) -> str:
        working = text
        forswords = sorted(self.stop_words, key=len, reverse=True)
        for w in forswords:
            pattern = re.compile(re.escape(w), re.IGNORECASE)
            working = pattern.sub("[REDACTED]", working)
        for k, v in self.custom_replacements.items():
            pattern = re.compile(re.escape(k), re.IGNORECASE)
            working = pattern.sub(v, working)
        return working

    def _load_config_file(self, path: str) -> Dict[str, Any]:
        resolved = self._resolve_config_path(path)
        text = ""
        with open(resolved, "r", encoding="utf-8") as fh:
            text = fh.read()
        s = text.strip()
        if s.startswith("{") or s.startswith("["):
            import json
            return json.loads(s)
        import yaml
        return yaml.safe_load(s) or {}

    @staticmethod
    def _resolve_config_path(path: str) -> str:
        if os.path.isabs(path) and os.path.exists(path):
            return path
        candidate = os.path.join("/opt/data/quickkitai_mvp", path)
        if os.path.exists(candidate):
            return candidate
        candidate2 = os.path.join(os.path.dirname(__file__), "..", path)
        if os.path.exists(candidate2):
            return candidate2
        return path

    def _rails_summary(self) -> Dict[str, Any]:
        return {
            "stop_topics": self.stop_topics,
            "stop_words": self.stop_words,
            "replacements": self.custom_replacements,
            "input_rails_enabled": self.input_rails_enabled,
            "output_rails_enabled": self.output_rails_enabled,
            "config_path": self.config_path,
        }
