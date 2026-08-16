"""Prometheus metrics for skill calls."""
from __future__ import annotations

from threading import Lock
from typing import Dict

try:
    from prometheus_client import Counter, Gauge, Histogram  # type: ignore
    _prometheus_ok = True
except Exception:
    class _Fake:
        def labels(self, *a, **k):
            return self
        def inc(self, *a, **k):
            pass
        def observe(self, *a, **k):
            pass
        def set(self, *a, **k):
            pass
    _prometheus_ok = False
    class Counter: pass  # type: ignore
    class Gauge: pass  # type: ignore
    class Histogram: pass  # type: ignore


class Metrics:
    def __init__(self) -> None:
        if _prometheus_ok:
            self.calls = Counter(
                "smart_skill_calls_total",
                "Total calls",
                ["skill", "action", "success"],
            )
            self.duration = Histogram(
                "smart_skill_duration_seconds",
                "Latency",
                ["skill", "action"],
            )
            self.tokens = Counter(
                "smart_skill_tokens_total",
                "Tokens",
                ["skill"],
            )
            self.cost = Counter(
                "smart_skill_cost_usd_total",
                "API cost",
                ["skill"],
            )
            self.errors = Counter(
                "smart_skill_errors_total",
                "Errors",
                ["skill", "action"],
            )
        else:
            self.calls = self.duration = self.tokens = self.cost = self.errors = None  # type: ignore[assignment]


_metrics = Metrics()
_lock = Lock()


def record_call(skill: str, action: str, success: bool, duration_ms: float = 0.0, tokens: int = 0, cost: float = 0.0) -> None:
    if not _prometheus_ok:
        return
    lab_s = "1" if success else "0"
    try:
        _metrics.calls.labels(skill=skill, action=action, success=lab_s).inc()
        _metrics.duration.labels(skill=skill, action=action).observe(duration_ms / 1000.0)
        if tokens:
            _metrics.tokens.labels(skill=skill).inc(tokens)
        if cost:
            _metrics.cost.labels(skill=skill).inc(cost)
        if not success:
            _metrics.errors.labels(skill=skill, action=action).inc()
    except Exception:
        pass
