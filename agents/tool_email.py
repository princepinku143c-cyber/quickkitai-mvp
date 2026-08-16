#!/usr/bin/env python3
"""
QuickKitAI — Email Tool
========================
Send emails via SendGrid API or SMTP.
Supports: plain text, HTML, attachments, templates.

Usage:
    from agents.tool_email import EmailTool
    email = EmailTool()
    email.send(to="user@example.com", subject="Hello", body="World")
"""

from __future__ import annotations

import json
import logging
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional

logger = logging.getLogger("tool_email")

# Config — set via env vars or config/twenty.yaml
SENDGRID_API_KEY = os.environ.get("SENDGRID_API_KEY", "")
SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.sendgrid.net")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USER = os.environ.get("SMTP_USER", "apikey")
SMTP_PASS = os.environ.get("SMTP_PASS", SENDGRID_API_KEY)
DEFAULT_FROM = os.environ.get("EMAIL_FROM", "noreply@quickkitai.com")
DEFAULT_FROM_NAME = os.environ.get("EMAIL_FROM_NAME", "QuickKitAI")


class EmailTool:
    """Send emails via SMTP or SendGrid API."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or SENDGRID_API_KEY
        self.from_email = DEFAULT_FROM
        self.from_name = DEFAULT_FROM_NAME

    def send(self, to: str, subject: str, body: str,
             html: Optional[str] = None, cc: Optional[list] = None,
             bcc: Optional[list] = None) -> dict:
        """Send an email via SMTP."""
        if not self.api_key:
            logger.warning("[Email] No API key configured — using dry-run mode")
            return self._dry_run(to, subject, body)

        try:
            msg = MIMEMultipart("alternative")
            msg["From"] = f"{self.from_name} <{self.from_email}>"
            msg["To"] = to
            msg["Subject"] = subject

            if cc:
                msg["Cc"] = ", ".join(cc)
            if bcc:
                msg["Bcc"] = ", ".join(bcc)

            # Attach plain text and HTML
            msg.attach(MIMEText(body, "plain"))
            if html:
                msg.attach(MIMEText(html, "html"))

            recipients = [to] + (cc or []) + (bcc or [])

            with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
                server.starttls()
                server.login(SMTP_USER, self.api_key)
                server.sendmail(self.from_email, recipients, msg.as_string())

            logger.info("[Email] Sent to %s: '%s'", to, subject)
            return {"success": True, "to": to, "subject": subject, "recipients": len(recipients)}

        except Exception as e:
            logger.error("[Email] Failed to send to %s: %s", to, e)
            return {"success": False, "to": to, "subject": subject, "error": str(e)}

    def send_template(self, to: str, template_name: str,
                      variables: dict) -> dict:
        """Send using a template."""
        templates = {
            "welcome": (
                f"Hi {variables.get('name', 'there')},\n\n"
                f"Welcome to QuickKitAI! We're excited to have you on board.\n\n"
                f"Your account is ready. Here's what you can do:\n"
                f"- Track leads and deals\n"
                f"- Automate follow-ups\n"
                f"- Sync with Twenty CRM\n\n"
                f"Best regards,\nQuickKitAI Team"
            ),
            "followup": (
                f"Hi {variables.get('name', 'there')},\n\n"
                f"Just following up on our previous conversation. "
                f"Would you be available for a quick call this week?\n\n"
                f"Best regards,\nQuickKitAI Team"
            ),
            "report": (
                f"Hi {variables.get('name', 'there')},\n\n"
                f"Here's your {variables.get('period', 'weekly')} report:\n"
                f"{variables.get('summary', 'No data available')}\n\n"
                f"Best regards,\nQuickKitAI Team"
            ),
        }

        body = templates.get(template_name, f"Template '{template_name}' not found")
        subject = variables.get("subject", f"QuickKitAI - {template_name.title()}")

        return self.send(to, subject, body)

    def send_bulk(self, recipients: list[dict]) -> list[dict]:
        """Send emails to multiple recipients.
        Each recipient: {"to": str, "subject": str, "body": str, ...}
        """
        results = []
        for r in recipients:
            result = self.send(
                to=r["to"],
                subject=r.get("subject", "QuickKitAI Update"),
                body=r.get("body", ""),
                html=r.get("html"),
            )
            results.append(result)
        return results

    def _dry_run(self, to: str, subject: str, body: str) -> dict:
        """Dry-run mode when no API key."""
        logger.info("[Email][DRY-RUN] Would send to %s: '%s'", to, subject)
        return {
            "success": True,
            "dry_run": True,
            "to": to,
            "subject": subject,
            "body_preview": body[:200],
        }

    def health(self) -> dict:
        """Check if email tool is configured."""
        return {
            "configured": bool(self.api_key),
            "mode": "live" if self.api_key else "dry-run",
            "from": self.from_email,
            "smtp_host": SMTP_HOST,
        }


if __name__ == "__main__":
    import sys
    email = EmailTool()
    if len(sys.argv) > 3:
        result = email.send(sys.argv[1], sys.argv[2], sys.argv[3])
        print(json.dumps(result, indent=2))
    else:
        print(json.dumps(email.health(), indent=2))
