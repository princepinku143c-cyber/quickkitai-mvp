import json, urllib.request, asyncio, time

PROMPT = "Cinematic product ad for an AI business platform: sleek futuristic dashboard with glowing blue robot assistant, chat bubbles showing lead capture, CRM pipeline cards, deep navy background with electric blue purple gradient glow, smooth camera pan, premium corporate style"

async def main():
    d = json.loads(urllib.request.urlopen("http://127.0.0.1:9222/json/list", timeout=6).read().decode())
    pika = next((t for t in d if "pika" in (t.get("url") or "") and t.get("type") == "page"), None)
    if not pika:
        print("NO_PIKA_TAB"); return
    import websockets
    async with websockets.connect(pika["webSocketDebuggerUrl"], subprotocols=[]) as ws:
        js = """
        (function(){
          const tas=document.querySelectorAll('textarea');
          if(!tas.length) return 'NO_TA';
          const ta=[...tas].find(t=>t.offsetParent!==null && t.offsetWidth>300) || tas[0];
          const setter=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set;
          setter.call(ta, PROMPT_VAL);
          ta.dispatchEvent(new Event('input',{bubbles:true}));
          ta.dispatchEvent(new Event('change',{bubbles:true}));
          ta.focus();
          return 'SET_OK:'+ta.value.length;
        })()
        """
        js = js.replace("PROMPT_VAL", json.dumps(PROMPT))
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate", "params": {"expression": js, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 1:
                print("SET:", str(m.get("result", {}).get("result", {}).get("value", "?"))[:120])
                break
        await ws.send(json.dumps({"id": 2, "method": "Input.dispatchKeyEvent", "params": {"type": "keyDown", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13}}))
        await ws.send(json.dumps({"id": 3, "method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13}}))
        await asyncio.sleep(8)
        expr = "JSON.stringify({body:(document.body?document.body.innerText:'').slice(0,220)})"
        await ws.send(json.dumps({"id": 4, "method": "Runtime.evaluate", "params": {"expression": expr, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 4:
                print("AFTER:", str(m.get("result", {}).get("result", {}).get("value", "?"))[:250])
                break

asyncio.run(main())