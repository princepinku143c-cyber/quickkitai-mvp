import os
import unittest
from pathlib import Path
from unittest.mock import patch

from agents.twenty_client import TwentyClient
import vps_webhook


class FoundationHardeningTests(unittest.TestCase):
    def test_twenty_client_prefers_runtime_credentials(self):
        with patch.dict(os.environ, {
            "TWENTY_BASE_URL": "https://crm.quickkitai.com/",
            "TWENTY_API_KEY": "runtime-key",
            "TWENTY_WORKSPACE_ID": "workspace",
        }, clear=False):
            client = TwentyClient(Path("/definitely/missing/twenty.yaml"))
        self.assertEqual(client.rest_url, "https://crm.quickkitai.com/rest")
        self.assertEqual(client.headers["Authorization"], "Bearer runtime-key")

    def test_source_config_contains_no_credentials(self):
        config = Path(__file__).parents[1] / "config" / "twenty.yaml"
        text = config.read_text()
        self.assertIn('api_key: ""', text)
        self.assertIn('secret: ""', text)

    def test_vps_webhook_requires_runtime_credentials(self):
        with patch.object(vps_webhook, "VPS", ""), patch.object(vps_webhook, "SECRET", ""):
            result = vps_webhook.exec_cmd("true")
        self.assertFalse(result["success"])
        self.assertIn("required", result["error"])


if __name__ == "__main__":
    unittest.main()
