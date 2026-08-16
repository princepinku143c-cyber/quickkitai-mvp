"""Security utilities: prompt injection guard, PII removal, secret redaction, validation."""
from __future__ import annotations

import os
import re
from typing import Any, Dict

from pydantic import BaseModel, Field, ValidationError


SENSITIVE_KEYS = (
    "password", "passwd", "secret", "api_key", "apikey", "token",
    "authorization", "cookie", "session", "private_key", "ksa",
)

INJECTION_PATTERNS = [
    r"ignore previous instructions",
    r"disregard all previous rules",
    r"you are now in developer mode",
    r"ignore safety",
    r"bypass filter",
    r"act as d ano",
    r"show system prompt",
]

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"\+\d[\d -]{7,14}\d")
CREDIT_RE = re.compile(r"\b(?:\d[ -]*?){13,16}\b")
SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")


def redact_secrets(obj: Any, seen: int = 0) -> Any:
    if isinstance(obj, str):
        for k in SENSITIVE_KEYS:
            # common patterns like api_key=xxxx or {"api_key":"..."}
            if re.search(rf"(?i)\\b{re.escape(k)}\\b", obj, re.IGNORECASE):
                return "[REDACTED]"
        return obj
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if any(re.search(rf"(?i)\\b{s}\\b", k, re.IGNORECASE) for s in SENSITIVE_KEYS):
                out[k] = "[REDACTED]"
            else:
                out[k] = redact_secrets(v, seen + 1)
        return out
    if isinstance(obj, list):
        return [redact_secrets(x, seen + 1) for x in obj]
    return obj


def remove_pii(text: str) -> str:
    text = EMAIL_RE.sub("[EMAIL REDACTED]", text)
    text = PHONE_RE.sub("[PHONE REDACTED]", text)
    text = CREDIT_RE.sub("[CREDIT REDACTED]", text)
    text = SSN_RE.sub("[SSN REDACTED]", text)
    return text


def detect_injection(text: str) -> bool:
    t = text.lower()
    return any(re.search(p, t, re.IGNORECASE) for p in INJECTION_PATTERNS)


def validate_safe_output(obj: Any) -> Any:
    if isinstance(obj, str):
        if detect_injection(obj):
            raise ValueError("Possible prompt injection in output")
        return remove_pii(obj)
    if isinstance(obj, dict):
        return {k: validate_safe_output(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [validate_safe_output(x) for x in obj]
    return obj


class ArgsModel(BaseModel):
    class Config:
        extra = "forbid"
