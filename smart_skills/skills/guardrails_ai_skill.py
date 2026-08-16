"""Smart Skill: guardrails_ai - LLM output validation for safety, format, and quality."""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional, Union

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult
from smart_skills.security import detect_injection, remove_pii


class GuardrailsAISkill(SmartSkill):
    metadata = SkillMetadata(
        name="guardrails_ai",
        version="1.0.0",
        description="Validate LLM output for safety, format, and quality",
        capabilities=["output_validation", "format_checks", "safety_filters"],
        input_schema={"text": "str", "format": "str", "banned_words": "list", "max_length": "int"},
        output_schema={"passed": "bool", "reasons": "list", "sanitized": "str"},
    )

    def __init__(self) -> None:
        super().__init__()
        self._default_banned_words = {
            "malware",
            "exploit",
            "attack",
            "hack",
            "weapon",
            "terrorist",
            "bomb",
            "illegal",
        }

    # Public API required
    def validate_output(
        self,
        text: Union[str, List[str]],
        format: str = "text",
        banned_words: Optional[List[str]] = None,
        max_length: Optional[int] = None,
    ) -> Dict[str, Any]:
        def _run() -> Dict[str, Any]:
            reasons: List[str] = []
            passed = True

            if isinstance(text, list):
                text_values = text
            else:
                text_values = [text]

            sanitized_values = []
            for item in text_values:
                item_reasons, item_passed, item_sanitized = self._validate_single_item(
                    item, format, banned_words, max_length
                )
                reasons.extend(item_reasons)
                passed = passed and item_passed
                sanitized_values.append(item_sanitized)

            sanitized = sanitized_values if isinstance(text, list) else sanitized_values[0]
            return {
                "passed": passed,
                "reasons": reasons,
                "sanitized": sanitized,
                "format": format,
                "input_length": len(text_values),
            }

        return self._execute_with_retry("validate_output", _run)

    def _validate_single_item(
        self,
        text: str,
        format: str,
        banned_words: Optional[List[str]],
        max_length: Optional[int],
    ) -> tuple[List[str], bool, str]:
        reasons: List[str] = []
        passed = True
        working = str(text)

        # Injection guard
        if detect_injection(working):
            reasons.append("injection_detected")
            passed = False

        # PII removal
        sanitized = remove_pii(working)
        if sanitized != working:
            reasons.append("pii_removed")

        # max length check
        if max_length is not None and len(sanitized) > max_length:
            reasons.append(f"max_length_exceeded:{len(sanitized)}")
            passed = False

        # banned words
        banned = banned_words or list(self._default_banned_words)
        lower_text = sanitized.lower()
        matched = [w for w in banned if w.lower() in lower_text]
        if matched:
            reasons.append(f"banned_words:{','.join(matched)}")
            passed = False

        # format checks
        fmt = (format or "text").lower().strip()
        if fmt == "json":
            fmt_ok, fmt_reason = self._validate_json_format(sanitized)
            if not fmt_ok:
                reasons.append(f"format_error:{fmt_reason}")
                passed = False
        elif fmt == "markdown":
            fmt_ok, fmt_reason = self._validate_markdown_format(sanitized)
            if not fmt_ok:
                reasons.append(f"format_error:{fmt_reason}")
                passed = False
        elif fmt == "code":
            fmt_ok, fmt_reason = self._validate_code_format(sanitized)
            if not fmt_ok:
                reasons.append(f"format_error:{fmt_reason}")
                passed = False
        elif fmt != "text":
            reasons.append(f"unknown_format:{fmt}")

        # soft quality checks
        if sanitized.strip() == "":
            reasons.append("empty_output")
            passed = False

        return reasons, passed, sanitized

    @staticmethod
    def _validate_json_format(text: str) -> tuple[bool, str]:
        s = text.strip()
        if s.startswith("```"):
            lines = s.splitlines()
            if len(lines) >= 3 and lines[0].startswith("```") and lines[-1].strip() == "```":
                s = "\n".join(lines[1:-1])
            else:
                s = s.strip("`")
        try:
            json.loads(s)
            return True, ""
        except Exception as e:
            return False, f"invalid_json:{e}"

    @staticmethod
    def _validate_markdown_format(text: str) -> tuple[bool, str]:
        # Heuristic: ensure no HTML tags and reasonable plain text content.
        if re.search(r"<[^>]{1,100}>", text):
            return False, "html_tags_detected"
        return True, ""

    @staticmethod
    def _validate_code_format(text: str) -> tuple[bool, str]:
        # Heuristic: looks like at least one common code marker.
        positives = [
            text.strip().startswith("```"),
            "def " in text,
            "function " in text,
            "class " in text,
            "return " in text,
            "import " in text,
            text.strip().startswith("#!/"),
        ]
        if any(positives):
            return True, ""
        return False, "no_code_markers"

    def add_banned_word(self, word: str) -> Dict[str, Any]:
        word = word.strip()
        if word and word not in self._default_banned_words:
            self._default_banned_words.add(word)
        return {"banned_words": sorted(self._default_banned_words)}

    def add_banned_words(self, words: List[str]) -> Dict[str, Any]:
        for w in words:
            w = w.strip()
            if w:
                self._default_banned_words.add(w)
        return {"banned_words": sorted(self._default_banned_words)}
