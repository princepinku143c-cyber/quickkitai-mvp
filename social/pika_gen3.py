import json, urllib.request, asyncio, time

async def main():
    d = json.loads(urllib.request.urlopen("http://127.0.0.1:9222/json/list", timeout=6).read().decode())
    pika = next((t for t in d if "pika" in (t.get("url") or "") and t.get("type") == "page"), None)
    if not pika:
        print("NO_PIKA_TAB"); return
    import websockets
    async with websockets.connect(pika["webSocketDebuggerUrl"], subprotocols=[]) as ws:
        # Close any overlays (mobile app / upgrade popups) via Escape + click close buttons
        js = """
        (function(){
          // click elements with close/x/skip text
          const els=Array.from(document.querySelectorAll('button,span,div,a'));
          const clicks=[];
          for(const e of els){
            const t=(e.innerText||'').trim();
            if((t==='Skip offer'||t==='Close'||t==='X'||t==='✕'||t==='No thanks'||t==='Dismiss') && e.children.length===0){
              e.click(); clicks.push(t); break;
            }
          }
          // focus textarea
          const tas=document.querySelectorAll('textarea');
          if(tas.length){ tas[0].focus(); }
          return JSON.stringify({clicks});
        })()
        """
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate", "params": {"expression": js, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 1:
                print("CLEAN:", str(m.get("result", {}).get("result", {}).get("value", "?"))[:150])
                break
        await asyncio.sleep(2)
        # Press Enter to submit
        await ws.send(json.dumps({"id": 2, "method": "Input.dispatchKeyEvent", "params": {"type": "keyDown", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13}}))
        await ws.send(json.dumps({"id": 3, "method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13}}))
        await asyncio.sleep(12)
        expr = "JSON.stringify({url:location.href,body:(document.body?document.body.innerText:'').slice(0,300)})"
        await ws.send(json.dumps({"id": 4, "method": "Runtime.evaluate", "params": {"expression": expr, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 4:
                print("AFTER:", str(m.get("result", {}).get("result", {}).get("value", "?"))[:300])
                break

asyncio.run(main())