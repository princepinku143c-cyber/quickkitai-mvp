#!/usr/bin/env python3
"""
QuickKitAI Postgres MCP Server — direct DB access for agents.
Connect to any postgres database using webhook or direct.
"""
import json, sys, subprocess, urllib.request, uuid

WEBHOOK = "http://172.17.0.1:9001/exec"

def exec_sql(sql: str) -> dict:
    """Execute SQL via root webhook"""
    payload = json.dumps({"command": f'docker exec quickkitai_postgres psql -U quickkitai -d quickkitai -c "{sql}" --csv'}).encode()
    req = urllib.request.Request(WEBHOOK, data=payload, headers={"Content-Type": "application/json"})
    resp = json.loads(urllib.request.urlopen(req, timeout=30).read())
    return {"output": resp.get("output", ""), "error": resp.get("error", "")}

def list_tables():
    r = exec_sql("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' ORDER BY table_name")
    return r

def query_table(table: str, limit: int = 10):
    r = exec_sql(f'SELECT * FROM "{table}" LIMIT {limit}')
    return r

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    if cmd == "list":
        print(json.dumps(list_tables(), indent=2))
    elif cmd == "query":
        table = sys.argv[2]
        limit = int(sys.argv[3]) if len(sys.argv) > 3 else 10
        print(json.dumps(query_table(table, limit), indent=2))
    else:
        print(json.dumps(exec_sql(cmd), indent=2))
