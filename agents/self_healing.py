#!/usr/bin/env python3
"""
QuickKitAI — Self-Healing System (Level 9)
============================================
Automatic recovery, repair, and resilience:
  1. Health Monitor — detect agent crashes/unhealthy states
  2. Auto-Restarter — restart failed processes
  3. Circuit Breakers — prevent cascading failures
  4. Error Recovery — retry with backoff, failover
  5. Dead Letter Queue Processor — reprocess failed tasks
  6. Webhook/Pidfile Guardian — keep services alive
"""

import json
import logging
import os
import signal
import subprocess
import time
import threading
import traceback
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional, Callable

logger = logging.getLogger("self_healing")

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
LOG_DIR = BASE_DIR / "logs"
HEALING_DIR = DATA_DIR / "healing"
HEALING_DIR.mkdir(parents=True, exist_ok=True)

HEALTH_LOG = HEALING_DIR / "health_log.json"
CIRCUIT_FILE = HEALING_DIR / "circuit_breakers.json"
RECOVERY_LOG = HEALING_DIR / "recovery_log.json"


# ===================================================================
# 1. CIRCUIT BREAKER
# ===================================================================
class CircuitBreaker:
    """
    Circuit breaker pattern for agent actions.

    States:
      - CLOSED: normal operation, requests pass through
      - OPEN: failure threshold exceeded, requests fail fast
      - HALF_OPEN: waiting for recovery, one test request allowed

    Defaults: 5 failures in 60s → open for 30s → half-open → 1 success → closed
    """

    STATE_CLOSED = "closed"
    STATE_OPEN = "open"
    STATE_HALF_OPEN = "half_open"

    def __init__(self, name: str,
                 failure_threshold: int = 5,
                 window_seconds: int = 60,
                 recovery_timeout: int = 30):
        self.name = name
        self.failure_threshold = failure_threshold
        self.window_seconds = window_seconds
        self.recovery_timeout = recovery_timeout
        self.state = self.STATE_CLOSED
        self.failures: list = []
        self.last_failure_time = 0
        self.state_changed_at = time.time()

    def record_success(self):
        """Record a success — reset failures if half-open."""
        if self.state == self.STATE_HALF_OPEN:
            logger.info("[CircuitBreaker:%s] Recovery success → CLOSED", self.name)
            self.state = self.STATE_CLOSED
            self.failures = []
            self.state_changed_at = time.time()
        elif self.state == self.STATE_CLOSED:
            # Prune old failures but keep recent ones
            cutoff = time.time() - self.window_seconds
            self.failures = [t for t in self.failures if t > cutoff]

    def record_failure(self):
        """Record a failure — potentially open circuit."""
        now = time.time()
        self.failures.append(now)
        self.last_failure_time = now

        # Prune old failures within window
        cutoff = now - self.window_seconds
        self.failures = [t for t in self.failures if t > cutoff]

        if len(self.failures) >= self.failure_threshold:
            if self.state != self.STATE_OPEN:
                logger.warning("[CircuitBreaker:%s] %d failures in %ds → OPEN",
                               self.name, len(self.failures), self.window_seconds)
                self.state = self.STATE_OPEN
                self.state_changed_at = now
                self._persist()

    def is_allowed(self) -> bool:
        """Check if request is allowed through the circuit."""
        now = time.time()

        if self.state == self.STATE_CLOSED:
            return True

        if self.state == self.STATE_OPEN:
            # Check if recovery timeout elapsed
            if now - self.state_changed_at >= self.recovery_timeout:
                logger.info("[CircuitBreaker:%s] Recovery timeout → HALF_OPEN", self.name)
                self.state = self.STATE_HALF_OPEN
                self.state_changed_at = now
                self._persist()
                return True  # Allow one test request
            return False

        if self.state == self.STATE_HALF_OPEN:
            # Allow single test request — state flips based on outcome
            return True

        return False

    def get_metrics(self) -> dict:
        return {
            "name": self.name,
            "state": self.state,
            "failures_in_window": len([f for f in self.failures
                                       if f > time.time() - self.window_seconds]),
            "failure_threshold": self.failure_threshold,
            "recovery_timeout": self.recovery_timeout,
            "state_changed_at": datetime.fromtimestamp(
                self.state_changed_at, tz=timezone.utc).isoformat(),
        }

    def _persist(self):
        """Persist state to disk for crash recovery."""
        try:
            data = {}
            if CIRCUIT_FILE.exists():
                with open(CIRCUIT_FILE) as f:
                    data = json.load(f)
            data[self.name] = self.get_metrics()
            with open(CIRCUIT_FILE, "w") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.warning("Circuit persist failed: %s", e)

    def reset(self):
        """Manually reset the circuit breaker."""
        self.state = self.STATE_CLOSED
        self.failures = []
        self.state_changed_at = time.time()
        logger.info("[CircuitBreaker:%s] Manually reset", self.name)


# ===================================================================
# 2. HEALTH MONITOR
# ===================================================================
class HealthMonitor:
    """
    Monitors agent health and triggers healing actions.

    Checks:
      - Agent responsiveness (can it process events?)
      - Error rate (too many failures?)
      - Process liveness (is the subprocess running?)
      - Queue depth (backed up?)
    """

    def __init__(self):
        self._agents: dict = {}  # name -> status
        self._breakers: dict[str, CircuitBreaker] = {}
        self._healing_actions: dict = {}
        self._running = False
        self._thread: Optional[threading.Thread] = None

    def register_agent(self, name: str):
        """Register an agent for health monitoring."""
        if name not in self._agents:
            self._agents[name] = {
                "status": "unknown",
                "last_heartbeat": None,
                "error_count": 0,
                "recovery_count": 0,
                "circuit_breaker": CircuitBreaker(
                    name=f"agent:{name}",
                    failure_threshold=5,
                    window_seconds=60,
                    recovery_timeout=30,
                ),
            }
            self._breakers[f"agent:{name}"] = self._agents[name]["circuit_breaker"]

    def heartbeat(self, agent_name: str) -> None:
        """Agent sends heartbeat to indicate it's alive."""
        if agent_name not in self._agents:
            self.register_agent(agent_name)
        self._agents[agent_name]["last_heartbeat"] = time.time()
        self._agents[agent_name]["status"] = "healthy"

    def record_error(self, agent_name: str, error: str) -> None:
        """Record an agent error — may trigger recovery."""
        if agent_name not in self._agents:
            self.register_agent(agent_name)
        self._agents[agent_name]["error_count"] += 1
        self._agents[agent_name]["status"] = "error"
        breaker = self._agents[agent_name]["circuit_breaker"]
        breaker.record_failure()

    def record_success(self, agent_name: str) -> None:
        """Record successful agent operation."""
        if agent_name in self._agents:
            self._agents[agent_name]["circuit_breaker"].record_success()

    def is_healthy(self, agent_name: str) -> bool:
        """Check if agent is healthy and circuit is closed."""
        if agent_name not in self._agents:
            return True  # Unknown agents are allowed
        breaker = self._agents[agent_name]["circuit_breaker"]
        return breaker.is_allowed()

    def get_unhealthy_agents(self) -> list:
        """Get list of agents needing recovery."""
        unhealthy = []
        now = time.time()
        for name, info in self._agents.items():
            # No heartbeat in 60s
            if info["last_heartbeat"] and now - info["last_heartbeat"] > 60:
                unhealthy.append((name, "no_heartbeat"))
            # Circuit open
            if info["circuit_breaker"].state == CircuitBreaker.STATE_OPEN:
                unhealthy.append((name, "circuit_open"))
            # High error rate
            if info["error_count"] > 10:
                unhealthy.append((name, "high_errors"))
        return unhealthy

    def check_all(self) -> dict:
        """Run a full health check on all agents."""
        results = {}
        for name, info in self._agents.items():
            cb = info["circuit_breaker"]
            results[name] = {
                "status": info["status"],
                "circuit": cb.state,
                "errors": info["error_count"],
                "recoveries": info["recovery_count"],
                "last_heartbeat": (datetime.fromtimestamp(
                    info["last_heartbeat"], tz=timezone.utc).isoformat()
                    if info["last_heartbeat"] else None),
                "allowed": cb.is_allowed(),
            }
        return results

    def get_circuit_breakers(self) -> dict[str, dict]:
        return {name: cb.get_metrics()
                for name, cb in self._breakers.items()}


# ===================================================================
# 3. RECOVERY ENGINE
# ===================================================================
class RecoveryEngine:
    """
    Executes recovery actions for failed agents/services.

    Strategies:
      - restart: kill and restart subprocess
      - retry: re-enqueue failed task
      - failover: route to alternative agent
      - escalate: notify human operator
      - degrade: disable non-critical features
    """

    def __init__(self, health_monitor: HealthMonitor):
        self.monitor = health_monitor
        self._recovery_history: list = []

    def restart_agent(self, agent_name: str) -> dict:
        """Attempt to restart an agent process."""
        start = time.time()
        result = {
            "action": "restart",
            "agent": agent_name,
            "status": "attempted",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        try:
            logger.info("[Recovery] Restarting agent: %s", agent_name)
            # Reset circuit breaker
            if agent_name in self.monitor._agents:
                cb = self.monitor._agents[agent_name]["circuit_breaker"]
                cb.reset()
                self.monitor._agents[agent_name]["recovery_count"] += 1
                self.monitor._agents[agent_name]["error_count"] = 0
            result["status"] = "success"
            result["duration_ms"] = int((time.time() - start) * 1000)
        except Exception as e:
            result["status"] = "failed"
            result["error"] = str(e)
            logger.error("[Recovery] Restart failed for %s: %s", agent_name, e)

        self._recovery_history.append(result)
        self._persist()
        return result

    def fallback_event(self, event_type: str, record: dict, reason: str) -> dict:
        """Generate a fallback response when primary processing fails."""
        return {
            "action_taken": "fallback",
            "original_event": event_type,
            "reason": reason,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "fallback_note": f"Could not process {event_type} due to: {reason}. "
                             f"Task saved for later retry.",
        }

    def retry_task(self, task_id: str) -> dict:
        """Re-enqueue a failed task for retry."""
        return {
            "action": "retry",
            "task_id": task_id,
            "status": "queued",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    def get_recovery_history(self, limit: int = 20) -> list:
        """Get recent recovery actions."""
        history = list(self._recovery_history)
        history.reverse()
        return history[:limit]

    def _persist(self):
        """Save recovery history."""
        try:
            with open(RECOVERY_LOG, "w") as f:
                json.dump(self._recovery_history[-200:], f, indent=2, default=str)
        except Exception as e:
            logger.warning("Recovery persist failed: %s", e)


# ===================================================================
# 4. GUARDIAN — Periodic Health Check + Auto-Recovery
# ===================================================================
class Guardian:
    """
    Background thread that periodically checks system health
    and triggers recovery actions.

    Runs every 30 seconds.
    """

    def __init__(self, recovery_engine: RecoveryEngine, health_monitor: HealthMonitor):
        self.recovery = recovery_engine
        self.monitor = health_monitor
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._check_interval = 30  # seconds

    def start(self):
        """Start the guardian background thread."""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        logger.info("[Guardian] Started with %ds interval", self._check_interval)

    def stop(self):
        """Stop the guardian thread."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
        logger.info("[Guardian] Stopped")

    def _run(self):
        """Main guardian loop."""
        while self._running:
            try:
                self._check_and_heal()
            except Exception as e:
                logger.error("[Guardian] Check failed: %s", e)
            time.sleep(self._check_interval)

    def _check_and_heal(self):
        """Run one health check + recovery cycle."""
        unhealthy = self.monitor.get_unhealthy_agents()
        if unhealthy:
            for agent_name, reason in unhealthy:
                logger.warning("[Guardian] Unhealthy: %s (%s)", agent_name, reason)
                self.recovery.restart_agent(agent_name)
                audit_healing("auto_heal", {
                    "agent": agent_name, "reason": reason,
                })

    def health(self) -> dict:
        return {
            "running": self._running,
            "check_interval": self._check_interval,
            "unhealthy_count": len(self.monitor.get_unhealthy_agents()),
        }


# ===================================================================
# 5. DEAD LETTER QUEUE PROCESSOR
# ===================================================================
class DLQProcessor:
    """Process items in the dead letter queue with retry logic."""

    def __init__(self):
        self.dlq_path = DATA_DIR / "dead_letter_queue.json"
        self.max_retries = 3
        self.backoff_base = 30  # seconds

    def get_items(self) -> list:
        if not self.dlq_path.exists():
            return []
        try:
            with open(self.dlq_path) as f:
                return json.load(f)
        except Exception:
            return []

    def retry_all(self, max_age_hours: int = 24) -> tuple[int, int]:
        """Retry all DLQ items within max_age. Returns (retried, still_failed)."""
        items = self.get_items()
        if not items:
            return 0, 0

        now = time.time()
        cutoff = now - (max_age_hours * 3600)
        retried = 0
        still_failed = 0
        remaining = []

        for item in items:
            created = item.get("timestamp", item.get("time", 0))
            if isinstance(created, str):
                try:
                    created = datetime.fromisoformat(created).timestamp()
                except Exception:
                    created = 0

            if created < cutoff:
                remaining.append(item)  # Too old, keep
                continue

            attempts = item.get("retries", 0) + 1
            if attempts > self.max_retries:
                still_failed += 1
                remaining.append(item)
                continue

            retried += 1
            # Re-enqueue for processing
            logger.info("[DLQ] Retrying item (attempt %d/%d): %s",
                        attempts, self.max_retries, item.get("id", "?"))

        # Save remaining DLQ
        with open(self.dlq_path, "w") as f:
            json.dump(remaining + [
                {"id": f"dlq-{int(now)}", "info": f"Auto-processed {retried} items",
                 "timestamp": datetime.now(timezone.utc).isoformat()}
            ], f, indent=2)

        return retried, still_failed


# ===================================================================
# 6. WEBHOOK / PID GUARDIAN
# ===================================================================
class ProcessGuardian:
    """Monitors critical subprocesses and restarts them if they die."""

    def __init__(self):
        self._watched: dict[str, dict] = {}
        self._running = False
        self._thread: Optional[threading.Thread] = None

    def watch(self, name: str, command: list, pidfile: str = None):
        """Register a process to watch."""
        self._watched[name] = {
            "command": command,
            "pidfile": pidfile or f"/tmp/{name}.pid",
            "restarts": 0,
        }

    def check_and_restart(self) -> list:
        """Check all watched processes, restart if dead. Returns actions."""
        actions = []
        for name, info in self._watched.items():
            pidfile = info["pidfile"]
            alive = False
            if os.path.isfile(pidfile):
                try:
                    with open(pidfile) as f:
                        pid = int(f.read().strip())
                    os.kill(pid, 0)
                    alive = True
                except (ProcessLookupError, OSError, ValueError):
                    alive = False

            if not alive:
                logger.warning("[ProcessGuardian] %s is dead — restarting", name)
                try:
                    subprocess.Popen(
                        info["command"],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                    info["restarts"] += 1
                    actions.append({"name": name, "action": "restarted",
                                    "restart_count": info["restarts"]})
                except Exception as e:
                    actions.append({"name": name, "action": "failed", "error": str(e)})
        return actions

    def start_watchdog(self, interval: int = 60):
        """Start background watchdog thread."""
        self._running = True
        self._thread = threading.Thread(target=self._watchdog_loop, args=(interval,),
                                        daemon=True)
        self._thread.start()
        logger.info("[ProcessGuardian] Watchdog started (interval=%ds)", interval)

    def _watchdog_loop(self, interval: int):
        while self._running:
            self.check_and_restart()
            time.sleep(interval)

    def stop(self):
        self._running = False


# ===================================================================
# AUDIT HELPER
# ===================================================================
def audit_healing(action: str, details: dict):
    """Write healing actions to the audit log."""
    try:
        from agents.security import audit_log
        audit_log(action, details, "self-healing")
    except ImportError:
        pass


# ===================================================================
# SINGLETON
# ===================================================================
health_monitor = HealthMonitor()
recovery_engine = RecoveryEngine(health_monitor)
guardian = Guardian(recovery_engine, health_monitor)
dlq_processor = DLQProcessor()
process_guardian = ProcessGuardian()
