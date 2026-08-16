"""Smart Skill: pydantic_ai - structured output + validation."""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional, Type

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult


class PydanticAISkill(SmartSkill):
    metadata = SkillMetadata(
        name="pydantic_ai",
        version="1.0.0",
        description="Validates LLM-style structured output against JSON schemas",
        capabilities=["schema_validation", "json_parsing", "structured_output"],
        input_schema={"raw": "str", "schema": "dict"},
        output_schema={"parsed": "dict", "errors": "list"},
    )

    # Public API required
    def parse_output(self, raw: str, schema: Dict[str, Any]) -> Dict[str, Any]:
        def _run() -> Dict[str, Any]:
            parsed = self._try_parse(raw, schema)
            validation = self.validate_against_schema(parsed, schema)
            return {
                "raw": raw,
                "parsed": parsed,
                "schema": schema,
                "validation": validation,
            }

        return self._execute_with_retry("parse_output", _run)

    def validate_against_schema(
        self, obj: Any, schema: Dict[str, Any]
    ) -> Dict[str, Any]:
        def _run() -> Dict[str, Any]:
            if not isinstance(schema, dict) or not schema:
                return {"valid": True, "errors": [], "warnings": ["empty schema"]}
            return self._validate_dict(obj, schema, path="")

        return self._execute_with_retry("validate_against_schema", _run)

    def to_json_schema(
        self, type_name: str, fields: Dict[str, Any]
    ) -> Dict[str, Any]:
        def _run() -> Dict[str, Any]:
            properties: Dict[str, Any] = {}
            required: List[str] = []
            for name, spec in fields.items():
                properties[name] = {
                    "title": name,
                    "type": spec.get("type", "string"),
                }
                if spec.get("description"):
                    properties[name]["description"] = spec["description"]
                if spec.get("enum"):
                    properties[name]["enum"] = spec["enum"]
                if spec.get("nullable", False):
                    properties[name]["type"] = [spec.get("type", "string"), "null"]
                if spec.get("required", False):
                    required.append(name)

            schema: Dict[str, Any] = {
                "title": type_name,
                "type": "object",
                "properties": properties,
            }
            if required:
                schema["required"] = required
            return schema

        return self._execute_with_retry("to_json_schema", _run)

    # Pure-Python parser/validator
    @staticmethod
    def _try_parse(raw: str, schema: Dict[str, Any]) -> Any:
        text = raw.strip()
        # Quick path: already JSON.
        if text.startswith("{") and text.endswith("}"):
            try:
                return json.loads(text)
            except Exception:
                pass
        if text.startswith("[") and text.endswith("]"):
            try:
                return json.loads(text)
            except Exception:
                pass

        # Extract first JSON object from text.
        m = _JSON_OBJECT_RE.search(text)
        if m:
            candidate = m.group(0)
        else:
            m2 = _JSON_ARRAY_RE.search(text)
            candidate = m2.group(0) if m2 else text
        try:
            return json.loads(candidate)
        except Exception:
            # Best-effort line-by-line parse of key:value pairs.
            return PydanticAISkill._kv_fallback(text)

    @classmethod
    def _validate_dict(cls, obj: Any, schema: Dict[str, Any], path: str) -> Dict[str, Any]:
        errors: List[str] = []
        warnings: List[str] = []
        expected_type = schema.get("type", "any")

        if expected_type == "any":
            return {"valid": obj is not None, "errors": errors, "warnings": warnings}

        if expected_type == "object":
            if not isinstance(obj, dict):
                return {
                    "valid": False,
                    "errors": [f"{path or '<root>'}: expected object, got {type(obj).__name__}"],
                    "warnings": warnings,
                }
            properties = schema.get("properties", {})
            required = schema.get("required", [])
            for key in required:
                if key not in obj:
                    p = f"{path}.{key}" if path else key
                    errors.append(f"missing required field: {p}")
            for key, value in obj.items():
                sub = properties.get(key, {"type": "any"})
                p = f"{path}.{key}" if path else key
                if sub.get("type") == "object" and isinstance(value, dict):
                    res = cls._validate_dict(value, sub, p)
                    errors.extend(res["errors"])
                    warnings.extend(res["warnings"])
                elif sub.get("type") == "array" and isinstance(value, list):
                    item_schema = sub.get("items", {"type": "any"})
                    for idx, item in enumerate(value):
                        res = cls._validate_dict(item, item_schema, f"{p}[{idx}]")
                        errors.extend(res["errors"])
                        warnings.extend(res["warnings"])
                elif sub.get("type") == "string" and not isinstance(value, str):
                    errors.append(f"{p}: expected string, got {type(value).__name__}")
                elif sub.get("type") == "integer" and not isinstance(value, int):
                    errors.append(f"{p}: expected integer, got {type(value).__name__}")
                elif sub.get("type") == "number" and not isinstance(value, (int, float)):
                    errors.append(f"{p}: expected number, got {type(value).__name__}")
                elif sub.get("type") == "boolean" and not isinstance(value, bool):
                    errors.append(f"{p}: expected boolean, got {type(value).__name__}")
                enum = sub.get("enum")
                if enum is not None and value not in enum:
                    errors.append(f"{p}: value {value!r} not in allowed enum {enum}")
            return {"valid": not errors, "errors": errors, "warnings": warnings}

        if expected_type == "array":
            if not isinstance(obj, list):
                return {
                    "valid": False,
                    "errors": [f"{path or '<root>'}: expected array, got {type(obj).__name__}"],
                    "warnings": warnings,
                }
            item_schema = schema.get("items", {"type": "any"})
            for idx, item in enumerate(obj):
                res = cls._validate_dict(item, item_schema, f"{path or '<root>'}[{idx}]")
                errors.extend(res["errors"])
                warnings.extend(res["warnings"])
            return {"valid": not errors, "errors": errors, "warnings": warnings}

        if expected_type == "string":
            if not isinstance(obj, str):
                return {"valid": False, "errors": [f"{path or '<root>'}: expected string, got {type(obj).__name__}"], "warnings": warnings}
            min_len = schema.get("minLength")
            max_len = schema.get("maxLength")
            if min_len is not None and len(obj) < min_len:
                errors.append(f"{path or '<root>'}: string too short ({len(obj)} < {min_len})")
            if max_len is not None and len(obj) > max_len:
                errors.append(f"{path or '<root>'}: string too long ({len(obj)} > {max_len})")
            pattern = schema.get("pattern")
            if pattern is not None and not re.search(pattern, obj):
                errors.append(f"{path or '<root>'}: pattern mismatch ({pattern})")
            return {"valid": not errors, "errors": errors, "warnings": warnings}

        if expected_type == "integer":
            if not isinstance(obj, int) or isinstance(obj, bool):
                return {"valid": False, "errors": [f"{path or '<root>'}: expected integer"], "warnings": warnings}
            return {"valid": True, "errors": errors, "warnings": warnings}

        if expected_type == "number":
            if not isinstance(obj, (int, float)) or isinstance(obj, bool):
                return {"valid": False, "errors": [f"{path or '<root>'}: expected number"], "warnings": warnings}
            return {"valid": True, "errors": errors, "warnings": warnings}

        if expected_type == "boolean":
            if not isinstance(obj, bool):
                return {"valid": False, "errors": [f"{path or '<root>'}: expected boolean"], "warnings": warnings}
            return {"valid": True, "errors": errors, "warnings": warnings}

        return {"valid": True, "errors": errors, "warnings": [f"unsupported type: {expected_type}"]}

    @staticmethod
    def _kv_fallback(text: str) -> Dict[str, Any]:
        out: Dict[str, Any] = {}
        for line in [line.strip() for line in text.splitlines() if ":" in line]:
            key, _, value = line.partition(":")
            out[key.strip()] = value.strip()
        return out


_JSON_OBJECT_RE = re.compile(r"\{.*?\}", re.DOTALL)
_JSON_ARRAY_RE = re.compile(r"\[.*?\]", re.DOTALL)
