#!/usr/bin/env python3
"""
QuickKitAI Postgres MCP Server — standard MCP protocol over stdio.
Provides: list_tables, query_table, run_sql tools.
"""
import json, sys, urllib.request, asyncio
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent
from pydantic import BaseModel

WEBHOOK = "http://172.17.0.1:9001/exec"
server = Server("quickkitai-postgres")

def exec_sql(sql: str) -> str:
    safe = sql.replace('"', '\\"').replace("'", "\\'")
    payload = json.dumps({"command": f'docker exec quickkitai_postgres psql -U quickkitai -d quickkitai -c "{safe}" --csv 2>&1 | head -50'}).encode()
    req = urllib.request.Request(WEBHOOK, data=payload, headers={"Content-Type":"application/json"})
    resp = json.loads(urllib.request.urlopen(req, timeout=30).read())
    return resp.get("output", "")[:5000]

@server.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(name="list_tables", description="List all tables in quickkitai database", inputSchema={"type":"object","properties":{}}),
        Tool(name="query_table", description="Query rows from a table", inputSchema={"type":"object","properties":{"table":{"type":"string"},"limit":{"type":"integer","default":10}}}),
        Tool(name="run_sql", description="Run any SQL query", inputSchema={"type":"object","properties":{"sql":{"type":"string"}}}),
    ]

@server.call_tool()
async def call_tool(name: str, args: dict) -> list:
    if name == "list_tables":
        result = exec_sql("SELECT table_name, table_schema FROM information_schema.tables ORDER BY table_schema, table_name LIMIT 30")
    elif name == "query_table":
        result = exec_sql(f'SELECT * FROM "{args.get("table")}" LIMIT {args.get("limit", 10)}')
    elif name == "run_sql":
        result = exec_sql(args.get("sql", ""))
    return [TextContent(type="text", text=result)]

async def main():
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(main())
