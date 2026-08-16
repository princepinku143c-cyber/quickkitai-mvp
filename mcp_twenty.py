#!/usr/bin/env python3
"""
QuickKitAI Twenty CRM MCP — agents can query/manage CRM via GraphQL.
Uses email+password auth directly (no API key needed).
"""
import json, sys, urllib.request

BASE = "https://crm.quickkitai.com"
EMAIL = "alonebubby@gmail.com"
PASSWORD = "963963963"

def gql(query: str, token: str = None) -> dict:
    headers = {"Content-Type": "application/json"}
    if token: headers["Authorization"] = f"Bearer {token}"
    data = json.dumps({"query": query}).encode()
    req = urllib.request.Request(f"{BASE}/graphql", data=data, headers=headers)
    try:
        resp = urllib.request.urlopen(req, timeout=15)
        return json.loads(resp.read())
    except Exception as e:
        return {"error": str(e)}

def login() -> dict:
    """Login to Twenty and get session token"""
    for mutation in ["generateToken", "loginByEmail", "signIn"]:
        q = 'mutation { %s(email:"%s",password:"%s") { token } }' % (mutation, EMAIL, PASSWORD)
        r = gql(q)
        if "errors" not in r:
            tok = r.get("data", {}).get(mutation, {}).get("token")
            if tok: return {"token": tok}
    return {"error": "Login failed"}

def get_companies(token: str, limit: int = 10):
    q = f'{{ companies(first: {limit}) {{ edges {{ node {{ id name domainName }} }} }} }}'
    return gql(q, token)

def get_people(token: str, limit: int = 10):
    q = f'{{ people(first: {limit}) {{ edges {{ node {{ id name email }} }} }} }}'
    return gql(q, token)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "login"
    if cmd == "login":
        print(json.dumps(login(), indent=2))
    elif cmd == "companies":
        tok = login().get("token")
        if tok: print(json.dumps(get_companies(tok), indent=2))
        else: print('{"error":"Login failed"}')
    elif cmd == "people":
        tok = login().get("token")
        if tok: print(json.dumps(get_people(tok), indent=2))
        else: print('{"error":"Login failed"}')
