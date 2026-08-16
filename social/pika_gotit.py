import json, urllib.request, asyncio, time

async def main():
    d = json.loads(urllib.request.urlopen("http://127.0.0.1:9222/json/list", timeout=6).read().decode())
    pika = next((t for t in d if "pika" in (t.get("url") or "") and t.get("type") == "page"), None)
    if not pika:
        print("NO_PIKA_TAB"); return
    import websockets
    async with websockets.connect(pika["webSocketDebuggerUrl"], subprotocols=[]) as ws:
        # click "Got it" to dismiss
        js = "(function(){const els=Array.from(document.querySelectorAll('button,span,div'));const b=els.find(e=>(e.innerText||'').trim()==='Got it');if(b){b.click();return 'GOTIT_CLICKED'}return 'NOTFOUND'})()"
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate", "params": {"expression": js, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 1:
                print("DISMISS:", str(m.get("result", {}).get("result", {}).get("value", "?"))[:80])
                break
        await asyncio.sleep(5)
        # check for generating videos in library / progress
        expr = "JSON.stringify({body:(document.body?document.body.innerText:'').slice(0,500)})"
        await ws.send(json.dumps({"id": 2, "method": "Runtime.evaluate", "params": {"expression": expr, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 2:
                print("AFTER:", str(m.get("result", {}).get("result", {}).get("value", "?"))[:500])
                break

asyncio.run(main())