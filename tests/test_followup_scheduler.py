import sqlite3
import tempfile
import unittest
from pathlib import Path

from agents.followup_scheduler import (
    FollowUpScheduler,
    JobStatus,
    process_followup_transition,
)


class FollowUpSchedulerTests(unittest.TestCase):
    def test_idempotent_enqueue_and_persistent_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "scheduler.sqlite"
            first = FollowUpScheduler(sqlite3.connect(path))
            payload = {"state": "new", "event": "start", "lead_id": "lead-1"}
            job = first.enqueue(payload, idempotency_key="lead-1:start")
            duplicate = first.enqueue(payload, idempotency_key="lead-1:start")
            self.assertEqual(job.job_id, duplicate.job_id)
            first.execute_due(process_followup_transition)
            self.assertEqual(first.get(job.job_id).status, JobStatus.SUCCEEDED)
            self.assertEqual(first.get(job.job_id).payload["state"], "active")

            second = FollowUpScheduler(sqlite3.connect(path))
            restored = second.get(job.job_id)
            self.assertEqual(restored.status, JobStatus.SUCCEEDED)
            self.assertEqual(restored.payload["lead_id"], "lead-1")

    def test_retry_backoff_and_dead_letter_are_bounded(self):
        now = [100.0]
        scheduler = FollowUpScheduler(clock=lambda: now[0], base_backoff=2, max_backoff=5)
        job = scheduler.enqueue({"state": "new", "event": "start"}, idempotency_key="retry", max_attempts=2)
        scheduler.execute_due(lambda _payload: (_ for _ in ()).throw(RuntimeError("temporary")))
        retry = scheduler.get(job.job_id)
        self.assertEqual(retry.status, JobStatus.PENDING)
        self.assertEqual(retry.attempts, 1)
        self.assertEqual(retry.run_at, 102.0)
        now[0] = 102.0
        scheduler.execute_due(lambda _payload: (_ for _ in ()).throw(RuntimeError("permanent")))
        dead = scheduler.get(job.job_id)
        self.assertEqual(dead.status, JobStatus.DEAD_LETTER)
        self.assertEqual(dead.attempts, 2)
        self.assertIn("permanent", dead.last_error)

    def test_pause_resume_and_limit(self):
        scheduler = FollowUpScheduler()
        paused = scheduler.enqueue({"state": "new", "event": "start"}, idempotency_key="paused")
        scheduler.pause(paused.job_id)
        self.assertEqual(scheduler.execute_due(process_followup_transition), [])
        scheduler.resume(paused.job_id)
        self.assertEqual(scheduler.execute_due(process_followup_transition, limit=1)[0].status, JobStatus.SUCCEEDED)

    def test_state_machine_wiring_rejects_invalid_transition_and_recovers_stale_work(self):
        now = [50.0]
        scheduler = FollowUpScheduler(clock=lambda: now[0])
        job = scheduler.enqueue({"state": "closed", "event": "start"}, idempotency_key="invalid")
        scheduler.execute_due(process_followup_transition)
        self.assertEqual(scheduler.get(job.job_id).status, JobStatus.PENDING)
        self.assertEqual(scheduler.get(job.job_id).attempts, 1)
        fresh = scheduler.enqueue({"state": "new", "event": "start"}, idempotency_key="stale")
        scheduler.execute_due(lambda _payload: (_ for _ in ()).throw(RuntimeError("crash")))
        # A retry is pending, so no stale running row remains; direct SQL simulates a crash window.
        scheduler.connection.execute("UPDATE followup_jobs SET status='running', updated_at=40 WHERE job_id=?", (fresh.job_id,))
        scheduler.connection.commit()
        self.assertEqual(scheduler.recover_stale(stale_after=5, now=50), 1)
        self.assertEqual(scheduler.get(fresh.job_id).status, JobStatus.PENDING)

    def test_heartbeat_health(self):
        now = [10.0]
        scheduler = FollowUpScheduler(clock=lambda: now[0])
        self.assertFalse(scheduler.healthy("worker-1", max_age=5))
        scheduler.heartbeat("worker-1")
        self.assertTrue(scheduler.healthy("worker-1", max_age=5))
        now[0] = 16.0
        self.assertFalse(scheduler.healthy("worker-1", max_age=5))


if __name__ == "__main__":
    unittest.main()
