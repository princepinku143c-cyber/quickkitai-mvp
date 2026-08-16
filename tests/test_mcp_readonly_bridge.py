import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mcp_readonly_bridge as bridge


class ReadOnlyMCPTests(unittest.TestCase):
    def test_initialize_and_tools_are_exposed(self):
        init = bridge.rpc({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        self.assertEqual(init["result"]["serverInfo"]["name"], "quickkitai-readonly")
        tools = bridge.rpc({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        names = {tool["name"] for tool in tools["result"]["tools"]}
        self.assertEqual(names, {"get_agent_health", "get_system_status", "search_leads", "get_lead"})

    def test_search_sanitizes_records_and_limits(self):
        class FakeCRM:
            def get_leads(self, limit):
                return [{"id": "1", "name": "Asha", "email": "asha@example.test", "secret": "must-not-leak"}]
        with patch.object(bridge, "_crm", return_value=FakeCRM()):
            result = bridge.call_tool("search_leads", {"query": "asha", "limit": 1})
        self.assertEqual(result["count"], 1)
        self.assertNotIn("secret", result["leads"][0])

    def test_unknown_tool_and_write_like_method_are_rejected(self):
        response = bridge.rpc({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "run_sql", "arguments": {}}})
        self.assertIn("error", response)
        response = bridge.rpc({"jsonrpc": "2.0", "id": 4, "method": "resources/list"})
        self.assertEqual(response["error"]["code"], -32601)

    def test_http_requires_token(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(RuntimeError):
                bridge.run_http("127.0.0.1", 0)


if __name__ == "__main__":
    unittest.main()
