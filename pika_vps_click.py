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
    click_text = sys.argv[1] if len(sys.argv) > 1 else ""
    wait = float(sys.argv[2]) if len(sys.argv) > 2 else 6
    url_filter = sys.argv[3] if len(sys.argv) > 3 else "pika.art"
    d = json.loads(urllib.request.urlopen("http://127.0.0.1:9222/json/list", timeout=6).read().decode())
    pages = [t for t in d if t.get("type") == "page"]
    target = None
    for p in pages:
        if url_filter in p.get("url", ""):
            target = p
            break
    if target is None:
        target = pages[0]
    print("TAB:", target["url"][:100])
    import websockets
    async with websockets.connect(target["webSocketDebuggerUrl"], subprotocols=[]) as ws:
        if click_text:
            js = """
            (() => {
              const els = [...document.querySelectorAll("a,button,[role=button]")];
              const txt = (e) => (e.innerText||"").trim().toLowerCase();
              const target = %s;
              const el = els.find(e => txt(e) === target) || els.find(e => txt(e).includes(target));
              if (el) { el.click(); return "clicked: " + target; }
              return "NOT FOUND: " + target + " | buttons: " + els.map(e=>txt(e)).filter(Boolean).slice(0,30).join("|");
            })()
            """ % json.dumps(click_text.lower())
            print("CLICK:", await evaljs(ws, 1, js))
        await asyncio.sleep(wait)
        state = await evaljs(ws, 2, "JSON.stringify({url:location.href,title:document.title,body:(document.body?document.body.innerText:'').slice(0,700)})")
        print("STATE:", str(state)[:1500])

asyncio.run(main())