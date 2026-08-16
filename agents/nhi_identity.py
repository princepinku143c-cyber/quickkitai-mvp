#!/usr/bin/env python3
"""
QuickKitAI - Non-Human Identity (Enterprise Gap #9)
Each agent gets a unique NHI credential (not user creds). Track + rotate.
No mocks - real token gen + store.
"""
import json, os, threading, secrets, hashlib

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "audit_logs", "nhi.json")
_lock = threading.Lock()

def _load():
    if os.path.exists(DATA):
        try:
            return json.load(open(DATA))
        except Exception:
            return {}
    return {}

def _save(s):
    os.makedirs(os.path.dirname(DATA), exist_ok=True)
    json.dump(s, open(DATA, "w"))

def provision(agent: str) -> dict:
    with _lock:
        s = _load()
        tok = secrets.token_urlsafe(24)
        s[agent] = {"nhi_id": f"nhi_{hashlib.sha256(agent.encode()).hexdigest()[:12]}",
                    "token_hash": hashlib.sha256(tok.encode()).hexdigest(),
                    "provisioned_at": time.time() if (time := __import__("time")) else 0,
                    "rotations": 0}
        _save(s)
        return {"agent": agent, "nhi_id": s[agent]["nhi_id"], "token": tok}

def rotate(agent: str) -> dict:
    with _lock:
        s = _load()
        if agent not in s:
            return provision(agent)
        tok = secrets.token_urlsafe(24)
        s[agent]["token_hash"] = hashlib.sha256(tok.encode()).hexdigest()
        s[agent]["rotations"] += 1
        _save(s)
        return {"agent": agent, "nhi_id": s[agent]["nhi_id"], "token": tok, "rotations": s[agent]["rotations"]}

def verify(agent: str, token: str) -> bool:
    s = _load().get(agent)
    if not s:
        return False
    return hashlib.sha256(token.encode()).hexdigest() == s["token_hash"]

def status(agent: str = None):
    s = _load()
    return s.get(agent) if agent else s

if __name__ == "__main__":
    r = provision("youtube")
    print("provisioned:", r["nhi_id"], "verify:", verify("youtube", r["token"]))
    r2 = rotate("youtube")
    print("rotated:", r2["rotations"], "old verify:", verify("youtube", r["token"]))
