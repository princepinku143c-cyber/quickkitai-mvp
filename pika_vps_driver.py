import json, urllib.request, asyncio, sys

async def send(ws, mid, method, params=None):
    payload = {"id": mid, "method": method}
    if params:
        payload["params"] = params
    await ws.send(json.dumps(payload))

async def evaljs(ws, mid, expr):
    await send(ws, mid, "Runtime.evaluate", {"expression": expr, "returnByValue": True})
    while True:
        m = json.loads(await ws.recv())
        if m.get("id") == mid:
            r = m.get("result", {})
            if "exceptionDetails" in r:
                return "JSERR: " + str(r["exceptionDetails"])[:300]
            return r.get("result", {}).get("value")

async def main():
    d = json.loads(urllib.request.urlopen("http://127.0.0.1:9222/json/list", timeout=6).read().decode())
    pages = [t for t in d if t.get("type") == "page"]
    target = None
    for p in pages:
        if "pika.art" in p.get("url", ""):
            target = p
            break
    if target is None:
        target = pages[0]
    print("TAB:", target["url"][:80])
    import websockets
    async with websockets.connect(target["webSocketDebuggerUrl"], subprotocols=[]) as ws:
        CLICK_JS = """
        (() => {
          const els = [...document.querySelectorAll("a,button")];
          const txt = (e) => (e.innerText||"").trim().toLowerCase();
          const el = els.find(e => txt(e) === "login");
          if (el) { el.click(); return "clicked login"; }
          return "no login btn: " + els.map(e=>txt(e)).filter(Boolean).slice(0,25).join("|");
        })()
        """
        print("CLICK:", await evaljs(ws, 1, CLICK_JS))
        await asyncio.sleep(6)
        state = await evaljs(ws, 2, "JSON.stringify({url:location.href,title:document.title,body:(document.body?document.body.innerText:'').slice(0,600)})")
        print("STATE:", str(state)[:1200])

asyncio.run(main())