import json, urllib.request, asyncio, time

PROMPT = "Cinematic product ad for an AI business platform: sleek futuristic dashboard with glowing blue robot assistant, chat bubbles showing lead capture, CRM pipeline cards, deep navy background with electric blue purple gradient glow, smooth camera pan, premium corporate style"

async def main():
    d = json.loads(urllib.request.urlopen("http://127.0.0.1:9222/json/list", timeout=6).read().decode())
    pika = next((t for t in d if "pika" in (t.get("url") or "") and t.get("type") == "page"), None)
    if not pika:
        print("NO_PIKA_TAB"); return
    import websockets
    async with websockets.connect(pika["webSocketDebuggerUrl"], subprotocols=[]) as ws:
        # focus the prompt textarea via JS (real user focus)
        js = """
        (function(){
          const tas=document.querySelectorAll('textarea');
          if(!tas.length) return 'NO_TA';
          const ta=[...tas].find(t=>t.offsetParent!==null && t.offsetWidth>300) || tas[0];
          ta.focus(); ta.click();
          return 'FOCUSED:'+tas.length;
        })()
        """
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate", "params": {"expression": js, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 1:
                print("FOCUS:", str(m.get("result", {}).get("result", {}).get("value", "?"))[:80])
                break
        await asyncio.sleep(1)
        # type real text via CDP Input.insertText (React sees it as user typing)
        await ws.send(json.dumps({"id": 2, "method": "Input.insertText", "params": {"text": PROMPT}}))
        await asyncio.sleep(2)
        # verify textarea value now
        expr = "JSON.stringify({v:document.querySelector('textarea')?document.querySelector('textarea').value.length:0})"
        await ws.send(json.dumps({"id": 3, "method": "Runtime.evaluate", "params": {"expression": expr, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 3:
                print("VAL_LEN:", str(m.get("result", {}).get("result", {}).get("value", "?"))[:80])
                break

asyncio.run(main())