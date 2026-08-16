import json, urllib.request, asyncio, time

PROMPT = "Cinematic product ad for an AI business platform: sleek futuristic dashboard with glowing blue robot assistant, chat bubbles showing lead capture, CRM pipeline cards, deep navy background with electric blue purple gradient glow, smooth camera pan, premium corporate style"

async def main():
    d = json.loads(urllib.request.urlopen("http://127.0.0.1:9222/json/list", timeout=6).read().decode())
    pika = next((t for t in d if "pika" in (t.get("url") or "") and t.get("type") == "page"), None)
    if not pika:
        print("NO_PIKA_TAB"); return
    import websockets
    async with websockets.connect(pika["webSocketDebuggerUrl"], subprotocols=[]) as ws:
        # 1. dismiss any popups (Skip offer / close)
        js = """
        (function(){
          const els=Array.from(document.querySelectorAll('button,span,div'));
          for(const e of els){
            const t=(e.innerText||'').trim();
            if((t==='Skip offer'||t==='Close'||t==='X'||t==='✕'||t==='Dismiss'||t==='No thanks') && e.children.length===0){
              e.click(); return 'CLOSED:'+t;
            }
          }
          return 'NO_POPUP';
        })()
        """
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate", "params": {"expression": js, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 1:
                print("POPUP:", str(m.get("result", {}).get("result", {}).get("value", "?"))[:60])
                break
        await asyncio.sleep(1)
        # 2. find prompt textarea, focus, clear, type real text
        js2 = """
        (function(){
          const tas=document.querySelectorAll('textarea');
          if(!tas.length) return 'NO_TA';
          const ta=[...tas].find(t=>t.offsetParent!==null && t.offsetWidth>300) || tas[0];
          ta.focus(); ta.click();
          const setter=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set;
          setter.call(ta,'');
          ta.dispatchEvent(new Event('input',{bubbles:true}));
          return 'FOCUSED';
        })()
        """
        await ws.send(json.dumps({"id": 2, "method": "Runtime.evaluate", "params": {"expression": js2, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 2:
                print("FOCUS:", str(m.get("result", {}).get("result", {}).get("value", "?"))[:60])
                break
        await asyncio.sleep(1)
        await ws.send(json.dumps({"id": 3, "method": "Input.insertText", "params": {"text": PROMPT}}))
        await asyncio.sleep(2)
        # verify value
        expr = "JSON.stringify({v:document.querySelector('textarea')?document.querySelector('textarea').value.length:0})"
        await ws.send(json.dumps({"id": 4, "method": "Runtime.evaluate", "params": {"expression": expr, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 4:
                print("VAL:", str(m.get("result", {}).get("result", {}).get("value", "?"))[:60])
                break
        # 3. press Enter
        await ws.send(json.dumps({"id": 5, "method": "Input.dispatchKeyEvent", "params": {"type": "keyDown", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13}}))
        await ws.send(json.dumps({"id": 6, "method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13}}))
        await asyncio.sleep(12)
        expr2 = "JSON.stringify({body:(document.body?document.body.innerText:'').slice(0,350)})"
        await ws.send(json.dumps({"id": 7, "method": "Runtime.evaluate", "params": {"expression": expr2, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 7:
                print("AFTER:", str(m.get("result", {}).get("result", {}).get("value", "?"))[:350])
                break

asyncio.run(main())