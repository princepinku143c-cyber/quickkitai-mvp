# QuickKitAI read-only MCP bridge

`mcp_readonly_bridge.py` exposes only four read operations:

- `get_agent_health`
- `get_system_status`
- `search_leads`
- `get_lead`

It does not import or call the root webhook, execute shell commands, expose
secrets, or provide CRM write tools. CRM records are reduced to an allowlist of
safe display fields before they leave the bridge.

## Local MCP endpoint

For a local stdio MCP client:

```sh
python3 /opt/data/quickkitai_mvp/mcp_readonly_bridge.py
```

For an authenticated local HTTP endpoint (use a real token in the environment,
not in a command history or source file):

```sh
export QUICKKITAI_MCP_TOKEN='change-this-to-a-long-random-token'
python3 /opt/data/quickkitai_mvp/mcp_readonly_bridge.py --http --port 8787
```

- Health: `GET http://127.0.0.1:8787/health` (no token needed)
- MCP JSON-RPC: `POST http://127.0.0.1:8787/mcp` with `Authorization: Bearer ...`
- HTTP binds to `127.0.0.1` by default; do not expose it directly to the internet.
  If ChatGPT requires a remotely reachable MCP URL, put it behind an
  authenticated HTTPS tunnel/reverse proxy with the same bearer token and
  explicit access control.

Tests:

```sh
python3 -m unittest discover -s tests -p 'test_mcp_readonly_bridge.py' -v
```
