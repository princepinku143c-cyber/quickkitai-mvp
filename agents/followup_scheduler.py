"""Persistent, bounded follow-up job scheduling primitives.

The scheduler is intentionally local and side-effect free with respect to CRM,
WhatsApp, and other external systems.  Callers provide a handler for the
actual work; the built-in real-estate handler only advances the existing
follow-up state machine.
"""
from __future__ import annotations

import json
import sqlite3
import time
import uuid
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Mapping

from agents.real_estate_domain import FollowUpStateMachine


class JobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    PAUSED = "paused"
    DEAD_LETTER = "dead_letter"


@dataclass(frozen=True)
class FollowUpJob:
    job_id: str
    idempotency_key: str
    payload: dict[str, Any]
    run_at: float
    attempts: int
    max_attempts: int
    status: JobStatus
    last_error: str | None


@dataclass(frozen=True)
class Heartbeat:
    worker_id: str
    checked_at: float


class FollowUpScheduler:
    """SQLite-backed scheduler with bounded retries and crash recovery."""

    def __init__(self, connection: sqlite3.Connection | None = None, *, clock: Callable[[], float] | None = None,
                 base_backoff: float = 1.0, max_backoff: float = 300.0):
        self.connection = connection or sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        self.clock = clock or time.time
        if base_backoff < 0 or max_backoff < 0 or base_backoff > max_backoff:
            raise ValueError("backoff bounds are invalid")
        self.base_backoff = base_backoff
        self.max_backoff = max_backoff
        self.connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS followup_jobs (
                job_id TEXT PRIMARY KEY,
                idempotency_key TEXT NOT NULL UNIQUE,
                payload TEXT NOT NULL,
                run_at REAL NOT NULL,
                attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
                max_attempts INTEGER NOT NULL CHECK (max_attempts > 0),
                status TEXT NOT NULL,
                last_error TEXT,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_followup_jobs_due
                ON followup_jobs(status, run_at);
            CREATE TABLE IF NOT EXISTS followup_heartbeats (
                worker_id TEXT PRIMARY KEY,
                checked_at REAL NOT NULL
            );
            """
        )
        self.connection.commit()

    def enqueue(self, payload: Mapping[str, Any], *, idempotency_key: str,
                run_at: float | None = None, max_attempts: int = 3) -> FollowUpJob:
        if not idempotency_key.strip():
            raise ValueError("idempotency_key is required")
        if max_attempts < 1:
            raise ValueError("max_attempts must be positive")
        now = self.clock()
        due = now if run_at is None else float(run_at)
        encoded = json.dumps(dict(payload), sort_keys=True, separators=(",", ":"))
        job_id = str(uuid.uuid4())
        self.connection.execute(
            """INSERT OR IGNORE INTO followup_jobs
               (job_id,idempotency_key,payload,run_at,attempts,max_attempts,status,last_error,created_at,updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (job_id, idempotency_key, encoded, due, 0, max_attempts, JobStatus.PENDING.value, None, now, now),
        )
        self.connection.commit()
        row = self.connection.execute(
            "SELECT * FROM followup_jobs WHERE idempotency_key = ?", (idempotency_key,)
        ).fetchone()
        assert row is not None
        return self._job(row)

    def get(self, job_id: str) -> FollowUpJob | None:
        row = self.connection.execute("SELECT * FROM followup_jobs WHERE job_id = ?", (job_id,)).fetchone()
        return self._job(row) if row else None

    def pause(self, job_id: str) -> FollowUpJob:
        self._set_status(job_id, JobStatus.PAUSED)
        return self._require(job_id)

    def resume(self, job_id: str, *, run_at: float | None = None) -> FollowUpJob:
        job = self._require(job_id)
        if job.status not in (JobStatus.PAUSED, JobStatus.DEAD_LETTER):
            raise ValueError("only paused or dead-letter jobs can be resumed")
        when = self.clock() if run_at is None else float(run_at)
        self.connection.execute(
            "UPDATE followup_jobs SET status=?, run_at=?, last_error=NULL, updated_at=? WHERE job_id=?",
            (JobStatus.PENDING.value, when, self.clock(), job_id),
        )
        self.connection.commit()
        return self._require(job_id)

    def execute_due(self, handler: Callable[[Mapping[str, Any]], Any], *, limit: int = 10,
                    now: float | None = None) -> list[FollowUpJob]:
        if limit < 1:
            raise ValueError("limit must be positive")
        current = self.clock() if now is None else float(now)
        results: list[FollowUpJob] = []
        for job in self._claim_due(current, limit):
            try:
                output = handler(job.payload)
            except Exception as exc:  # handler failures are persisted, never leaked as lost work
                self._fail(job, str(exc), current)
            else:
                payload = job.payload
                if isinstance(output, Mapping) and "state" in output:
                    payload = {**payload, "state": str(output["state"])}
                self.connection.execute(
                    "UPDATE followup_jobs SET status=?, payload=?, updated_at=? WHERE job_id=?",
                    (JobStatus.SUCCEEDED.value, json.dumps(payload, sort_keys=True, separators=(",", ":")),
                     self.clock(), job.job_id),
                )
                self.connection.commit()
            results.append(self._require(job.job_id))
        return results

    def heartbeat(self, worker_id: str, *, checked_at: float | None = None) -> Heartbeat:
        if not worker_id.strip():
            raise ValueError("worker_id is required")
        stamp = self.clock() if checked_at is None else float(checked_at)
        self.connection.execute(
            "INSERT INTO followup_heartbeats(worker_id,checked_at) VALUES(?,?) "
            "ON CONFLICT(worker_id) DO UPDATE SET checked_at=excluded.checked_at",
            (worker_id, stamp),
        )
        self.connection.commit()
        return Heartbeat(worker_id, stamp)

    def healthy(self, worker_id: str, *, max_age: float, now: float | None = None) -> bool:
        if max_age < 0:
            raise ValueError("max_age must be non-negative")
        row = self.connection.execute(
            "SELECT checked_at FROM followup_heartbeats WHERE worker_id = ?", (worker_id,)
        ).fetchone()
        current = self.clock() if now is None else float(now)
        return bool(row and current - float(row["checked_at"]) <= max_age)

    def recover_stale(self, *, stale_after: float, now: float | None = None) -> int:
        if stale_after < 0:
            raise ValueError("stale_after must be non-negative")
        current = self.clock() if now is None else float(now)
        result = self.connection.execute(
            """UPDATE followup_jobs SET status=?, run_at=?, updated_at=?
               WHERE status=? AND updated_at <= ?""",
            (JobStatus.PENDING.value, current, current, JobStatus.RUNNING.value, current - stale_after),
        )
        self.connection.commit()
        return result.rowcount

    def _claim_due(self, now: float, limit: int) -> list[FollowUpJob]:
        self.connection.execute("BEGIN IMMEDIATE")
        rows = self.connection.execute(
            "SELECT * FROM followup_jobs WHERE status=? AND run_at <= ? ORDER BY run_at, created_at LIMIT ?",
            (JobStatus.PENDING.value, now, limit),
        ).fetchall()
        claimed: list[FollowUpJob] = []
        for row in rows:
            self.connection.execute(
                "UPDATE followup_jobs SET status=?, attempts=attempts+1, updated_at=? WHERE job_id=?",
                (JobStatus.RUNNING.value, now, row["job_id"]),
            )
            claimed.append(self._job(row, status=JobStatus.RUNNING, attempts=int(row["attempts"]) + 1))
        self.connection.commit()
        return claimed

    def _fail(self, job: FollowUpJob, error: str, now: float) -> None:
        status = JobStatus.DEAD_LETTER if job.attempts >= job.max_attempts else JobStatus.PENDING
        delay = min(self.max_backoff, self.base_backoff * (2 ** max(job.attempts - 1, 0)))
        run_at = now + delay if status is JobStatus.PENDING else now
        self.connection.execute(
            "UPDATE followup_jobs SET status=?, run_at=?, last_error=?, updated_at=? WHERE job_id=?",
            (status.value, run_at, error[:1000], self.clock(), job.job_id),
        )
        self.connection.commit()

    def _set_status(self, job_id: str, status: JobStatus) -> None:
        job = self._require(job_id)
        if job.status in (JobStatus.SUCCEEDED, JobStatus.DEAD_LETTER) and status is JobStatus.PAUSED:
            raise ValueError("completed jobs cannot be paused")
        self.connection.execute(
            "UPDATE followup_jobs SET status=?, updated_at=? WHERE job_id=?",
            (status.value, self.clock(), job_id),
        )
        self.connection.commit()

    def _require(self, job_id: str) -> FollowUpJob:
        job = self.get(job_id)
        if job is None:
            raise KeyError(job_id)
        return job

    @staticmethod
    def _job(row: sqlite3.Row, *, status: JobStatus | None = None, attempts: int | None = None) -> FollowUpJob:
        return FollowUpJob(row["job_id"], row["idempotency_key"], json.loads(row["payload"]),
                           float(row["run_at"]), int(row["attempts"] if attempts is None else attempts),
                           int(row["max_attempts"]), status or JobStatus(row["status"]), row["last_error"])


def process_followup_transition(payload: Mapping[str, Any]) -> dict[str, str]:
    """Local scheduler handler wired to the real-estate follow-up state machine."""
    state = FollowUpStateMachine.transition(payload["state"], payload["event"])
    return {"state": state.value}
