import json, urllib.request, asyncio, time

async def main():
    d = json.loads(urllib.request.urlopen("http://127.0.0.1:9222/json/list", timeout=6).read().decode())
    pika = next((t for t in d if "pika" in (t.get("url") or "") and t.get("type") == "page"), None)
    if not pika:
        print("NO_PIKA_TAB"); return
    import websockets
    async with websockets.connect(pika["webSocketDebuggerUrl"], subprotocols=[]) as ws:
        # focus textarea + press Enter
        js = "(function(){const ta=document.querySelector('textarea');if(ta){ta.focus();return 'OK'}return 'NO'})()"
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate", "params": {"expression": js, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 1:
                print("FOCUS:", str(m.get("result", {}).get("result", {}).get("value", "?"))[:50]); break
        await asyncio.sleep(0.5)
        await ws.send(json.dumps({"id": 2, "method": "Input.dispatchKeyEvent", "params": {"type": "keyDown", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13}}))
        await ws.send(json.dumps({"id": 3, "method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13}}))
        await asyncio.sleep(15)
        expr = "JSON.stringify({url:location.href,body:(document.body?document.body.innerText:'').slice(0,300)})"
        await ws.send(json.dumps({"id": 4, "method": "Runtime.evaluate", "params": {"expression": expr, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 4:
                print("AFTER:", str(m.get("result", {}).get("result", {}).get("value", "?"))[:300])
                break

asyncio.run(main())