#!/usr/bin/env python3
"""Twenty CRM MCP Server — GraphQL via email+password."""
import json, urllib.request, asyncio
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

BASE = "https://crm.quickkitai.com"
EMAIL = "alonebubby@gmail.com"
PASSWORD = "963963963"
server = Server("quickkitai-twenty")

def gql(query, token=None):
    h = {"Content-Type":"application/json"}
    if token: h["Authorization"]=f"Bearer {token}"
    data = json.dumps({"query":query}).encode()
    req = urllib.request.Request(f"{BASE}/graphql", data=data, headers=h)
    try: return json.loads(urllib.request.urlopen(req,timeout=15).read())
    except Exception as e: return {"error":str(e)}

def login():
    for m in ["generateToken","loginByEmail","signIn"]:
        q='mutation{%s(email:"%s",password:"%s"){token}}'%(m,EMAIL,PASSWORD)
        r=gql(q)
        if "errors" not in r:
            tok=r.get("data",{}).get(m,{}).get("token")
            if tok: return tok
    return None

@server.list_tools()
async def list_tools():
    return [
        Tool(name="list_companies", desc="List CRM companies", inputSchema={"type":"object","properties":{"limit":{"type":"integer","default":5}}}),
        Tool(name="list_people", desc="List CRM people", inputSchema={"type":"object","properties":{"limit":{"type":"integer","default":5}}}),
    ]

@server.call_tool()
async def call_tool(name: str, args: dict):
    tok = login()
    if not tok: return [TextContent(type="text", text="Login failed")]
    limit = args.get("limit", 5)
    if name == "list_companies":
        q='{companies(first:%d){edges{node{id name domainName}}}}'%limit
        return [TextContent(type="text", text=json.dumps(gql(q,tok),indent=2))]
    elif name == "list_people":
        q='{people(first:%d){edges{node{id name email}}}}'%limit
        return [TextContent(type="text", text=json.dumps(gql(q,tok),indent=2))]

async def main():
    async with stdio_server() as (r,w): await server.run(r,w,server.create_initialization_options())
if __name__=="__main__": asyncio.run(main())
