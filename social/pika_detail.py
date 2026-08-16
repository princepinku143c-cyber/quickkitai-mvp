import json, urllib.request, asyncio, time

async def main():
    d = json.loads(urllib.request.urlopen("http://127.0.0.1:9222/json/list", timeout=6).read().decode())
    pika = next((t for t in d if "pika" in (t.get("url") or "") and t.get("type") == "page"), None)
    if not pika:
        print("NO_PIKA_TAB"); return
    import websockets
    async with websockets.connect(pika["webSocketDebuggerUrl"], subprotocols=[]) as ws:
        # click the first COMPLETED video card (middle-top: ~x 540 y 690)
        for ev in ["mousePressed", "mouseReleased"]:
            await ws.send(json.dumps({"id": 1, "method": "Input.dispatchMouseEvent", "params": {"type": ev, "x": 540, "y": 690, "button": "left", "clickCount": 1}}))
            await asyncio.sleep(0.3)
        await asyncio.sleep(7)
        expr = "JSON.stringify({url:location.href,body:(document.body?document.body.innerText:'').slice(0,400)})"
        await ws.send(json.dumps({"id": 2, "method": "Runtime.evaluate", "params": {"expression": expr, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 2:
                print("DETAIL:", str(m.get("result", {}).get("result", {}).get("value", "?"))[:400])
                break

asyncio.run(main())