"""Smart Skill: instructor - extraction schema + auto-retry guided extraction."""
from __future__ import annotations

import json
import re
import time
from typing import Any, Dict, List, Optional

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult
from smart_skills.security import detect_injection, remove_pii


class InstructorSkill(SmartSkill):
    metadata = SkillMetadata(
        name="instructor",
        version="1.0.0",
        description="Function-calling-style extraction with auto-retry on schema failure",
        capabilities=["schema_extraction", "auto_retry", "guided_extraction"],
        input_schema={"schema": "dict", "raw_text": "str"},
        output_schema={"extraction": "dict", "attempts": "int", "validation": "dict"},
    )

    def __init__(self) -> None:
        super().__init__()
        self.schemas: Dict[str, Dict[str, Any]] = {}

    # Public API required by task
    def extract(self, schema: Dict[str, Any], raw_text: str) -> Dict[str, Any]:
        def _run() -> Dict[str, Any]:
            if not isinstance(schema, dict):
                raise ValueError("Schema must be a dict")
            self.schemas[schema.get("name", "default")] = schema
            result = self._extract_once(schema, raw_text, attempt=1)
            validation = self._validate_schema(result["extraction"], schema)
            result["validation"] = validation
            return result

        return self._execute_with_retry("extract", _run)

    def retry_extract(
        self,
        schema: Dict[str, Any],
        raw_text: str,
        max_attempts: int = 3,
    ) -> Dict[str, Any]:
        last: Dict[str, Any] = {}
        for attempt in range(1, max(max_attempts, 1) + 1):
            candidate_raw = self._extract_once(schema, raw_text, attempt=attempt)
            validation = self._validate_schema(candidate_raw["extraction"], schema)
            candidate_raw["attempt"] = attempt
            candidate_raw["validation"] = validation
            last = candidate_raw
            if validation.get("valid", False):
                return last
            # on next attempt, if we had extracted something, feed it back as context
            raw_text = "Cleaned retry context: " + str(last.get("extraction", {}))
        return last

    # Pure Python extraction logic
    def _extract_once(
        self, schema: Dict[str, Any], raw_text: str, attempt: int = 1
    ) -> Dict[str, Any]:
        schema_name = schema.get("name", "default")
        text = remove_pii(raw_text)
        if detect_injection(text):
            return {
                "schema": schema_name,
                "output": {},
                "extraction": {},
                "success": False,
                "error": "possible prompt injection detected",
            }

        properties = schema.get("properties", {})
        extracted: Dict[str, Any] = {}
        prompt_suffix = ""
        if attempt > 1:
            prompt_suffix = " [retry attempt " + str(attempt) + "]"
        for field_name, field_schema in properties.items():
            ftype = field_schema.get("type", "string")
            enum_values = field_schema.get("enum")
            pattern = field_schema.get("pattern")
            value = _extract_field(text, field_name, ftype, enum_values, pattern)
            extracted[field_name] = value

        return {"schema": schema_name, "output": extracted, "extraction": extracted, "success": True}

    def _validate_schema(
        self, extraction: Dict[str, Any], schema: Dict[str, Any]
    ) -> Dict[str, Any]:
        errors: List[str] = []
        properties = schema.get("properties", {})
        required = schema.get("required", [])
        for key in required:
            if key not in extraction or extraction[key] is None:
                errors.append(f"missing required field: {key}")
        for key, spec in properties.items():
            if key not in extraction:
                continue
            value = extraction[key]
            enum_values = spec.get("enum")
            if enum_values is not None and value not in enum_values:
                errors.append(f"{key}: {value!r} not in allowed enum {enum_values}")
            expected_type = spec.get("type")
            if expected_type == "string" and not isinstance(value, str):
                errors.append(f"{key}: expected string, got {type(value).__name__}")
            elif expected_type == "integer" and not isinstance(value, int):
                errors.append(f"{key}: expected integer, got {type(value).__name__}")
            elif expected_type == "number" and not isinstance(value, (int, float)):
                errors.append(f"{key}: expected number, got {type(value).__name__}")
            elif expected_type == "boolean" and not isinstance(value, bool):
                errors.append(f"{key}: expected boolean, got {type(value).__name__}")
            pattern = spec.get("pattern")
            if pattern and isinstance(value, str) and not re.search(pattern, value):
                errors.append(f"{key}: pattern mismatch ({pattern})")
        valid = len(errors) == 0
        return {"valid": valid, "errors": errors}


def _extract_field(
    text: str,
    field_name: str,
    ftype: str,
    enum_values: Optional[List[str]],
    pattern: Optional[str],
) -> Any:
    # Try explicit label matches first.
    patterns = [
        rf"{re.escape(field_name)}\s*[:=]\s*(.+)",
        rf"\*\*{re.escape(field_name)}\*\*\s*[:=]?\s*(.+)",
        rf"{re.escape(field_name)}\s*-\s*(.+)",
    ]
    for regex in patterns:
        m = re.search(regex, text, re.IGNORECASE | re.MULTILINE)
        if m:
            value = _coerce(m.group(1).strip(), ftype, enum_values, pattern)
            if value is not None:
                return value

    # Last resort: if single required field, take first nonempty line.
    candidates = [
        line.strip() for line in text.splitlines() if line.strip() and line.strip() not in ("{", "}", "[", "]")
    ]
    for candidate in candidates:
        value = _coerce(candidate, ftype, enum_values, pattern)
        if value is not None:
            return value

    if ftype == "boolean":
        return False
    if ftype in ("integer", "number"):
        return 0
    if ftype == "array":
        return []
    return ""


def _coerce(value: str, ftype: str, enum_values: Optional[List[str]], pattern: Optional[str]) -> Any:
    if enum_values is not None:
        lower = value.lower()
        for opt in enum_values:
            if opt.lower() == lower:
                return opt
    if ftype == "boolean":
        if value.lower() in ("true", "yes", "y", "1"):
            return True
        if value.lower() in ("false", "no", "n", "0"):
            return False
        return None
    if ftype == "integer":
        try:
            return int(value)
        except ValueError:
            return None
    if ftype == "number":
        try:
            return float(value)
        except ValueError:
            return None
    if ftype == "array":
        if value.startswith("[") and value.endswith("]"):
            try:
                return json.loads(value)
            except Exception:
                return []
        return [item.strip() for item in value.split(",") if item.strip()]
    if pattern is not None:
        if not re.search(pattern, value):
            return None
    return value
