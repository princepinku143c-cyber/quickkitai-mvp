#!/usr/bin/env python3
"""
QuickKitAI — Human Approval System
=====================================
Manages human-in-the-loop approval for critical agent actions.

Features:
  - Approval queue: agents request approval before executing
  - Approve/Reject workflow via Telegram or API
  - Auto-approve configurable (for low-risk actions)
  - Expiry with default action (reject after timeout)
  - Audit log of all approvals/rejections

Usage:
    from agents.approval_system import approval_system

    # Request approval
    req_id = approval_system.request(
        action_type="send_email",
        summary="Send outreach to Rohit Verma",
        details={"to": "rohit@techcorp.in", "template": "cold_outreach"},
        risk_level=2,
        requested_by="sales",
        expiry_minutes=30,
    )

    # Approve via Telegram
    approval_system.approve(req_id, approved_by="@princekaada")

    # Check status
    status = approval_system.get_status(req_id)
"""

from __future__ import annotations

import json
import logging
import uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger("approval_system")

APPROVAL_FILE = Path(__file__).resolve().parent.parent / "data" / "approval_queue.json"
AUDIT_FILE = Path(__file__).resolve().parent.parent / "data" / "approval_audit.json"


class ApprovalSystem:
    """Human-in-the-loop approval system."""

    def __init__(self):
        self.approval_path = APPROVAL_FILE
        self.audit_path = AUDIT_FILE
        self.approval_path.parent.mkdir(parents=True, exist_ok=True)
        for p in [self.approval_path, self.audit_path]:
            if not p.is_file():
                self._write(p, [])

    # ── File I/O ────────────────────────────────────────────────────────

    def _read(self, path: Path) -> list[dict]:
        try:
            with open(path) as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return []

    def _write(self, path: Path, data: list[dict]) -> None:
        tmp = path.with_suffix(".tmp")
        with open(tmp, "w") as f:
            json.dump(data, f, indent=2)
        import os
        os.replace(tmp, path)

    # ── Core Operations ─────────────────────────────────────────────────

    def request(self, action_type: str, summary: str, details: dict,
                risk_level: int = 2, requested_by: str = "agent",
                expiry_minutes: int = 60,
                auto_approve_if: Optional[dict] = None) -> str:
        """Request human approval for an action.
        
        Args:
            action_type: e.g. "send_email", "close_deal", "schedule_meeting"
            summary: One-line description for the user
            details: Full action payload for execution
            risk_level: 1(low) 2(medium) 3(high) 4(critical)
            requested_by: Which agent/system requested
            expiry_minutes: Auto-reject after this many minutes
            auto_approve_if: Optional conditions for auto-approval
            
        Returns:
            Request ID (UUID)
        """
        # Check auto-approval conditions
        if auto_approve_if:
            if self._check_auto_approve(auto_approve_if, details):
                req_id = str(uuid.uuid4())
                self._log_audit(req_id, action_type, summary, requested_by,
                                "auto_approved", "system", "Auto-approval conditions met")
                logger.info("[Approval] Auto-approved: %s (%s)", req_id, summary)
                return req_id  # Auto-approved

        req_id = str(uuid.uuid4())

        request = {
            "id": req_id,
            "action_type": action_type,
            "summary": summary,
            "details": details,
            "risk_level": risk_level,
            "requested_by": requested_by,
            "requested_at": datetime.now(timezone.utc).isoformat(),
            "status": "pending",
            "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=expiry_minutes)).isoformat(),
            "approved_by": None,
            "decision_at": None,
            "notes": "",
        }

        queue = self._read(self.approval_path)
        queue.append(request)
        self._write(self.approval_path, queue)

        logger.info("[Approval] Request created: %s — %s (risk:%d)", 
                    req_id, summary, risk_level)
        return req_id

    def approve(self, req_id: str, approved_by: str = "user",
                notes: str = "") -> bool:
        """Approve a pending request."""
        queue = self._read(self.approval_path)
        for req in queue:
            if req["id"] == req_id and req["status"] == "pending":
                req["status"] = "approved"
                req["approved_by"] = approved_by
                req["decision_at"] = datetime.now(timezone.utc).isoformat()
                req["notes"] = notes
                self._write(self.approval_path, queue)
                self._log_audit(req_id, req["action_type"], req["summary"],
                                req["requested_by"], "approved", approved_by, notes)
                logger.info("[Approval] Approved by %s: %s", approved_by, req_id)
                return True
        return False

    def reject(self, req_id: str, rejected_by: str = "user",
               reason: str = "Rejected by human") -> bool:
        """Reject a pending request."""
        queue = self._read(self.approval_path)
        for req in queue:
            if req["id"] == req_id and req["status"] == "pending":
                req["status"] = "rejected"
                req["approved_by"] = rejected_by
                req["decision_at"] = datetime.now(timezone.utc).isoformat()
                req["notes"] = reason
                self._write(self.approval_path, queue)
                self._log_audit(req_id, req["action_type"], req["summary"],
                                req["requested_by"], "rejected", rejected_by, reason)
                logger.info("[Approval] Rejected by %s: %s — %s", rejected_by, req_id, reason)
                return True
        return False

    def get_status(self, req_id: str) -> Optional[dict]:
        """Get the current status of an approval request."""
        queue = self._read(self.approval_path)
        for req in queue:
            if req["id"] == req_id:
                return req
        return None

    def list_pending(self, action_type: Optional[str] = None,
                     risk_level_min: int = 1) -> list[dict]:
        """List all pending requests, optionally filtered."""
        queue = self._read(self.approval_path)
        now = datetime.now(timezone.utc).isoformat()
        result = []

        for req in queue:
            if req["status"] != "pending":
                continue

            # Check expiry
            if req["expires_at"] <= now:
                req["status"] = "expired"
                self._write(self.approval_path, queue)
                self._log_audit(req["id"], req["action_type"], req["summary"],
                                req["requested_by"], "expired", "system",
                                "Request expired")
                continue

            if action_type and req["action_type"] != action_type:
                continue
            if req["risk_level"] < risk_level_min:
                continue

            result.append(req)

        return result

    def wait_for_decision(self, req_id: str, poll_seconds: int = 2,
                          timeout_seconds: int = 120) -> str:
        """Poll until a decision is made (for synchronous use)."""
        import time
        deadline = time.time() + timeout_seconds

        while time.time() < deadline:
            status = self.get_status(req_id)
            if status and status["status"] != "pending":
                return status["status"]
            time.sleep(poll_seconds)

        # Timeout — auto-reject
        self.reject(req_id, "system", "Request timed out")
        return "timed_out"

    def cancel(self, req_id: str, reason: str = "Cancelled") -> bool:
        """Cancel a pending request."""
        queue = self._read(self.approval_path)
        for req in queue:
            if req["id"] == req_id and req["status"] == "pending":
                req["status"] = "cancelled"
                req["decision_at"] = datetime.now(timezone.utc).isoformat()
                req["notes"] = reason
                self._write(self.approval_path, queue)
                self._log_audit(req_id, req["action_type"], req["summary"],
                                req["requested_by"], "cancelled", "system", reason)
                return True
        return False

    # ── Telegram-friendly output ───────────────────────────────────────

    def format_for_telegram(self, req: dict) -> str:
        """Format an approval request for Telegram display."""
        risk_icons = {1: "🟢", 2: "🟡", 3: "🟠", 4: "🔴"}
        icon = risk_icons.get(req.get("risk_level", 2), "🟡")

        expires = req.get("expires_at", "")
        try:
            dt = datetime.fromisoformat(expires)
            expires_str = dt.strftime("%d %b %Y, %I:%M %p")
        except (ValueError, TypeError):
            expires_str = expires

        text = (
            f"🔔 *Approval Required: {req['action_type']}*\n"
            f"{icon} Risk Level: {req['risk_level']}/4\n"
            f"📝 *{req['summary']}*\n"
            f"👤 Requested by: {req['requested_by']}\n"
            f"⏳ Expires: {expires_str}\n\n"
            f"To approve: `/approve {req['id']}`\n"
            f"To reject: `/reject {req['id']}`\n"
        )
        return text

    def format_pending_summary(self) -> str:
        """Format a summary of all pending requests."""
        pending = self.list_pending()
        if not pending:
            return "✅ No pending approval requests."

        lines = ["🔔 *Pending Approvals*", f"Total: {len(pending)}\n"]
        for i, req in enumerate(pending, 1):
            risk_name = {1: "Low", 2: "Med", 3: "High", 4: "Critical"}
            rl = risk_name.get(req["risk_level"], "Unknown")
            lines.append(
                f"{i}. *{req['action_type']}* (Risk: {rl})\n"
                f"   {req['summary'][:80]}\n"
                f"   ID: `{req['id']}`\n"
            )
        return "\n".join(lines)

    # ── Internal ────────────────────────────────────────────────────────

    def _check_auto_approve(self, conditions: dict, details: dict) -> bool:
        """Check if auto-approval conditions are met."""
        for key, expected in conditions.items():
            actual = details.get(key)
            if actual != expected and expected is not True:
                return False
        return True

    def _log_audit(self, req_id: str, action_type: str, summary: str,
                   requested_by: str, decision: str, decided_by: str,
                   notes: str) -> None:
        """Log approval decision to audit trail."""
        audit_entry = {
            "id": req_id,
            "action_type": action_type,
            "summary": summary,
            "requested_by": requested_by,
            "decision": decision,
            "decided_by": decided_by,
            "notes": notes,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        audit = self._read(self.audit_path)
        audit.append(audit_entry)
        # Keep last 500
        if len(audit) > 500:
            audit = audit[-500:]
        self._write(self.audit_path, audit)

    def count_pending(self) -> int:
        """Count pending approval requests."""
        return len(self.list_pending())

    def health(self) -> dict:
        """Get health status of approval system."""
        pending = self.list_pending()
        audit = self._read(self.audit_path)
        return {
            "pending_count": len(pending),
            "audit_count": len(audit),
            "pending_requests": [
                {"id": r["id"], "action": r["action_type"],
                 "summary": r["summary"][:50], "risk": r["risk_level"]}
                for r in pending
            ],
        }


# Singleton
approval_system = ApprovalSystem()


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "health":
        print(json.dumps(approval_system.health(), indent=2))
    elif len(sys.argv) > 1 and sys.argv[1] == "pending":
        print(approval_system.format_pending_summary())
    else:
        print(f"Approval System — Singleton")
        print(f"Pending: {approval_system.count_pending()}")
        print(f"Audit entries: {len(approval_system._read(AUDIT_FILE))}")
