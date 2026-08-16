import json, urllib.request, asyncio, time

async def main():
    d = json.loads(urllib.request.urlopen("http://127.0.0.1:9222/json/list", timeout=6).read().decode())
    pika = next((t for t in d if "pika" in (t.get("url") or "") and t.get("type") == "page"), None)
    if not pika:
        print("NO_PIKA_TAB"); return
    import websockets
    async with websockets.connect(pika["webSocketDebuggerUrl"], subprotocols=[]) as ws:
        # try clicking the submit arrow near prompt: last button in bottom toolbar
        js = """
        (function(){
          // find all buttons, pick the last one (submit arrow) or one with svg arrow
          const btns=Array.from(document.querySelectorAll('button'));
          const cands=btns.filter(b=>{
            const svg=b.querySelector('svg');
            const txt=(b.innerText||'').trim();
            return (svg && txt.length<20) || ['16:9 · 480p','5s','2.5','Tools'].includes(txt);
          });
          const last=cands[cands.length-1];
          if(last){ last.click(); return 'CLICKED_LAST:'+btns.length; }
          return 'NO_BTN:'+btns.length;
        })()
        """
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate", "params": {"expression": js, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 1:
                print("CLICK:", str(m.get("result", {}).get("result", {}).get("value", "?"))[:120])
                break
        await asyncio.sleep(15)
        expr = "JSON.stringify({url:location.href,body:(document.body?document.body.innerText:'').slice(0,300)})"
        await ws.send(json.dumps({"id": 2, "method": "Runtime.evaluate", "params": {"expression": expr, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 2:
                print("AFTER:", str(m.get("result", {}).get("result", {}).get("value", "?"))[:300])
                break

asyncio.run(main())