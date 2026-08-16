"""Base class for all Smart Skills with retry, timeout, fallback, logging, metrics."""
from __future__ import annotations

import asyncio
import functools
import logging
import time
import traceback
from abc import ABC
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Callable, Coroutine, Dict, List, Optional, TypeVar

import pydantic

from .config import get_config
from .metrics import record_call
from .security import (
    validate_safe_output,
    redact_secrets,
    remove_pii,
    detect_injection,
)

try:
    import structlog  # type: ignore
    log = structlog.get_logger("smart_skills")
except Exception:  # pragma: no cover
    log = logging.getLogger("smart_skills")

F = TypeVar("F", bound=Callable[..., Any])


class SkillMetadata(pydantic.BaseModel):
    name: str
    version: str = "1.0.0"
    author: str = ""
    description: str = ""
    capabilities: List[str] = []
    input_schema: Dict[str, Any] = {}
    output_schema: Dict[str, Any] = {}
    dependencies: List[str] = []
    required_models: List[str] = []
    timeout_seconds: float = 30.0
    retry_attempts: int = 2
    retry_backoff: float = 0.5


class SkillResult(pydantic.BaseModel):
    skill: str
    action: str
    success: bool
    data: Any = None
    error: Optional[str] = None
    duration_ms: float = 0.0
    tokens_used: int = 0
    api_cost_usd: float = 0.0


class SmartSkill(ABC):
    metadata: SkillMetadata

    def __init__(self) -> None:
        self._executor = ThreadPoolExecutor(max_workers=4)
        self._cache: Dict[str, Any] = {}

    def _execute_now(
        self,
        action: str,
        func: Callable[..., Any],
        *args: Any,
        **kwargs: Any,
    ) -> SkillResult:
        start = time.perf_counter()
        log.info(
            "skill.execute.start",
            skill=self.metadata.name,
            action=action,
            args_type=str(type(args)),
            keys=list(kwargs.keys())[:10],
        )
        try:
            result = func(*args, **kwargs)
            duration_ms = (time.perf_counter() - start) * 1000
            safe = validate_safe_output(result)
            record_call(
                skill=self.metadata.name,
                action=action,
                success=True,
                duration_ms=duration_ms,
            )
            log.info(
                "skill.execute.success",
                skill=self.metadata.name,
                action=action,
                duration_ms=round(duration_ms, 3),
            )
            return SkillResult(
                skill=self.metadata.name,
                action=action,
                success=True,
                data=redact_secrets(safe),
                duration_ms=round(duration_ms, 3),
            )
        except Exception as e:  # pragma: no cover - safety net
            duration_ms = (time.perf_counter() - start) * 1000
            record_call(
                skill=self.metadata.name,
                action=action,
                success=False,
                duration_ms=duration_ms,
            )
            err = "".join(traceback.format_exception_only(type(e), e)).strip()
            log.error(
                "skill.execute.error",
                skill=self.metadata.name,
                action=action,
                err=err,
                duration_ms=round(duration_ms, 3),
            )
            return SkillResult(
                skill=self.metadata.name,
                action=action,
                success=False,
                error=err,
                duration_ms=round(duration_ms, 3),
            )

    def _execute_with_retry(
        self,
        action: str,
        func: Callable[..., Any],
        *args: Any,
        **kwargs: Any,
    ) -> SkillResult:
        attempts = max(1, int(self.metadata.retry_attempts))
        last: Optional[SkillResult] = None
        for i in range(1, attempts + 1):
            last = self._execute_now(action, func, *args, **kwargs)
            if last.success:
                return last
            backoff = self.metadata.retry_backoff * (2 ** (i - 1))
            log.warning(
                "skill.retry",
                skill=self.metadata.name,
                action=action,
                attempt=i,
                backoff=backoff,
            )
            time.sleep(backoff)
        return last or SkillResult(
            skill=self.metadata.name, action=action, success=False, error="no result"
        )

    def action(self, name: str):  # decorator helper
        def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
            @functools.wraps(func)
            def wrapper(*args: Any, **kwargs: Any) -> Any:
                if kwargs.pop("_return_raw", False):
                    return self._execute_with_retry(name, func, *args, **kwargs)
                r = self._execute_with_retry(name, func, *args, **kwargs)
                if not r.success:
                    raise RuntimeError(r.error)
                return r.data

            wrapper.__skill_action__ = True
            wrapper.action_name = name
            return wrapper

        return decorator

    def health_check(self) -> Dict[str, Any]:
        return {
            "skill": self.metadata.name,
            "status": "ok",
            "version": self.metadata.version,
        }
