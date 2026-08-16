#!/usr/bin/env python3
"""
QuickKitAI — WhatsApp Tool
============================
Send WhatsApp messages via Twilio API or WhatsApp Business API.

Config sources:
- Environment variables
- /opt/data/quickkitai_mvp/vault/credentials.json (whatsapp section)
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Optional

import requests

logger = logging.getLogger("tool_whatsapp")

VAULT_CREDENTIALS_PATH = Path("/opt/data/quickkitai_mvp/vault/credentials.json")


def _load_whatsapp_vault() -> dict:
    try:
        if VAULT_CREDENTIALS_PATH.exists():
            data = json.loads(VAULT_CREDENTIALS_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data.get("whatsapp", {}) if isinstance(data.get("whatsapp", {}), dict) else {}
    except Exception:
        pass
    return {}


class WhatsAppTool:
    """Send WhatsApp messages via Twilio or WhatsApp Business API."""

    def __init__(self):
        vault = _load_whatsapp_vault()

        # Twilio config
        self.twilio_sid = os.environ.get("TWILIO_ACCOUNT_SID", vault.get("twilio_account_sid", ""))
        self.twilio_token = os.environ.get("TWILIO_AUTH_TOKEN", vault.get("twilio_auth_token", ""))
        self.twilio_from = os.environ.get("TWILIO_WHATSAPP_FROM", vault.get("twilio_whatsapp_from", "whatsapp:+141****8886"))

        # WhatsApp Business API config
        self.wa_token = os.environ.get("WHATSAPP_API_TOKEN", vault.get("whatsapp_api_token", ""))
        self.wa_phone_id = os.environ.get("WHATSAPP_PHONE_ID", vault.get("whatsapp_phone_id", ""))
        self.provider = str(vault.get("provider", "")).strip().lower()
        self._mode = self._detect_mode()

    def _detect_mode(self) -> str:
        if self.provider in {"whatsapp_business", "meta", "cloud_api"}:
            if self.wa_token and self.wa_phone_id:
                return "whatsapp_business"
        if self.provider == "twilio":
            if self.twilio_sid and self.twilio_token and self.twilio_from:
                return "twilio"

        if self.wa_token and self.wa_phone_id:
            return "whatsapp_business"
        if self.twilio_sid and self.twilio_token and self.twilio_from:
            return "twilio"
        return "dry_run"

    def send(self, to: str, message: str) -> dict:
        """Send a WhatsApp message."""
        if self._mode == "dry_run":
            return self._dry_run(to, message)

        if self._mode == "twilio":
            return self._send_via_twilio(to, message)
        return self._send_via_wa_business(to, message)

    def _send_via_twilio(self, to: str, message: str) -> dict:
        """Send via Twilio API."""
        if not to.startswith("whatsapp:"):
            to = f"whatsapp:{to}"

        try:
            url = f"https://api.twilio.com/2010-04-01/Accounts/{self.twilio_sid}/Messages.json"
            resp = requests.post(url, auth=(self.twilio_sid, self.twilio_token), data={
                "From": self.twilio_from,
                "To": to,
                "Body": message,
            }, timeout=15)
            data = resp.json()

            if resp.status_code == 201:
                logger.info("[WhatsApp] Sent via Twilio to %s (sid=%s)", to, data.get("sid"))
                return {"success": True, "to": to, "sid": data.get("sid"), "status": data.get("status")}
            else:
                logger.error("[WhatsApp] Twilio error: %s", data)
                return {"success": False, "error": data.get("message", str(resp.status_code))}

        except Exception as e:
            logger.error("[WhatsApp] Failed: %s", e)
            return {"success": False, "error": str(e)}

    def _send_via_wa_business(self, to: str, message: str) -> dict:
        """Send via WhatsApp Business API."""
        if not to.startswith("whatsapp:"):
            to = f"whatsapp:{to}"

        try:
            url = f"https://graph.facebook.com/v18.0/{self.wa_phone_id}/messages"
            headers = {
                "Authorization": f"Bearer {self.wa_token}",
                "Content-Type": "application/json",
            }
            payload = {
                "messaging_product": "whatsapp",
                "to": to.replace("whatsapp:", ""),
                "type": "text",
                "text": {"body": message},
            }

            resp = requests.post(url, headers=headers, json=payload, timeout=15)
            data = resp.json()

            if resp.status_code == 200:
                msg_id = data.get("messages", [{}])[0].get("id", "unknown")
                logger.info("[WhatsApp] Sent via WA Business to %s (id=%s)", to, msg_id)
                return {"success": True, "to": to, "message_id": msg_id}
            else:
                logger.error("[WhatsApp] WA Business error: %s", data)
                return {"success": False, "error": str(data)}

        except Exception as e:
            logger.error("[WhatsApp] Failed: %s", e)
            return {"success": False, "error": str(e)}

    def send_template(self, to: str, template_name: str, variables: dict) -> dict:
        """Send a templated WhatsApp message."""
        templates = {
            "welcome": f"👋 Hi {variables.get('name', 'there')}! Welcome to QuickKitAI. Your account is ready!",
            "reminder": f"⏰ Reminder: {variables.get('task', 'Follow-up')} due for {variables.get('name', 'lead')}.",
            "alert": f"⚠️ Alert: {variables.get('message', 'Something needs attention')}",
            "report": f"📊 {variables.get('name', 'Your')} report: {variables.get('summary', 'See details')}",
        }
        message = templates.get(template_name, template_name)
        return self.send(to, message)

    def _dry_run(self, to: str, message: str) -> dict:
        """Dry-run mode."""
        logger.info("[WhatsApp][DRY-RUN] Would send to %s: %.50s...", to, message)
        return {
            "success": True,
            "dry_run": True,
            "to": to,
            "message_preview": message[:200],
        }

    def health(self) -> dict:
        """Check WhatsApp tool status."""
        return {
            "mode": self._mode,
            "configured": self._mode != "dry_run",
            "provider": "twilio" if self._mode == "twilio" else "whatsapp_business" if self._mode == "whatsapp_business" else "none",
        }


if __name__ == "__main__":
    import sys
    wa = WhatsAppTool()
    if len(sys.argv) > 2:
        result = wa.send(sys.argv[1], sys.argv[2])
        print(json.dumps(result, indent=2))
    else:
        print(json.dumps(wa.health(), indent=2))
