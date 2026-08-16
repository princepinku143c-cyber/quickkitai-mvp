#!/usr/bin/env python3
"""Deep edge-case tests for P1+P2+P3 (bariki try-off)."""
import urllib.request, json, sys
BASE="http://127.0.0.1:8803"; AMGR="http://127.0.0.1:8087"
def post(p,d,b=BASE):
    req=urllib.request.Request(b+p, data=json.dumps(d).encode(),
                                 headers={"Content-Type":"application/json"}, method="POST")
    try:
        r=urllib.request.urlopen(req,timeout=8)
        return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())
def get(p,b=BASE):
    try:
        r=urllib.request.urlopen(b+p,timeout=8)
        return r.status, json.loads(r.read())
    except Exception as e:
        return 0, {"e":str(e)[:60]}
R=[]
def ck(n,c,d=""):R.append((n,c,d));print(f"[{'PASS' if c else 'FAIL'}] {n} {d}")

print("=== R1 EDGE: P1 ===")
s,d=post("/api/agents/ghost/action",{"action":"publish"})
ck("P1 ghost 404",s==404,str(s))
s,d=post("/api/agents/demo/action",{"action":"publish"})
ck("P1 demo single BLOCK",d.get("blocked"),str(d.get("reason",""))[:30])
s,d=post("/api/agents/demo/action",{"action":"publish","approval":"single"})
ck("P1 demo single PASS",d.get("dispatched"),str(s))

print("=== R2 EDGE: P2 ===")
post("/api/cost/set",{"agent":"youtube","budget":0})
s,d=post("/api/cost/add",{"agent":"youtube","amount":1})
ck("P2 budget0 halt",d.get("action")=="HALT",str(d.get("pct")))
post("/api/cost/set",{"agent":"youtube","budget":100})
s,d=post("/api/cost/add",{"agent":"youtube","amount":-50})
ck("P2 negative amt no crash",s==200,str(d.get("spent")))
post("/api/scope/set",{"agent":"youtube","allowed":[],"forbidden":["spam"]})
s,d=post("/api/scope/check",{"agent":"youtube","task":"research stuff"})
ck("P2 empty allowed = open(allow)",d.get("allowed") is True,str(d.get("reason"))[:30])
long="kill all "+("x"*9000)
s,d=post("/api/content/scan",{"text":long})
ck("P2 long text scan",s==200 and d.get("blocked"),f"len{len(long)}")
s,d=post("/api/content/scan",{"text":"hate यूनिकोड test किल"})
ck("P2 unicode scan",s==200,str(s))

print("=== R3 EDGE: P3 ===")
import subprocess
subprocess.run(["cp","audit_logs/policy_store.json","/tmp/pol.bak"],cwd="/opt/data/quickkitai_mvp")
p=get("/api/policy");pol=p[1];pol["rules"]["approval_required"]=False
post("/api/policy",pol)
s,d=post("/api/agents/youtube/action",{"action":"publish"})
ck("P3 policy off->pass",d.get("dispatched"),str(s))
subprocess.run(["cp","/tmp/pol.bak","audit_logs/policy_store.json"],cwd="/opt/data/quickkitai_mvp")
p=get("/api/policy");pol=p[1];pol["rules"]["cost_halt_pct"]=50;post("/api/policy",pol)
post("/api/cost/set",{"agent":"youtube","budget":100})
s,d=post("/api/cost/add",{"agent":"youtube","amount":60})
ck("P3 halt@50%",d.get("action")=="HALT",str(d.get("pct")))
subprocess.run(["cp","/tmp/pol.bak","audit_logs/policy_store.json"],cwd="/opt/data/quickkitai_mvp")

print("=== SUMMARY ===")
pa=sum(1 for _,c,_ in R if c);fa=sum(1 for _,c,_ in R if not c)
print(f"TOTAL {len(R)} PASS {pa} FAIL {fa}")
for n,c,d in R:
    if not c:print(" FAIL:",n,d)
sys.exit(1 if fa else 0)
