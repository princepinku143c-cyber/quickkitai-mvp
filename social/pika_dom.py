import json, urllib.request, asyncio, time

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
          const ceds=document.querySelectorAll('[contenteditable=true], [contenteditable=""]');
          const inputs=document.querySelectorAll('input');
          let out={tas:tas.length,ceds:ceds.length,inputs:inputs.length};
          // describe first few textareas
          out.taInfo=[];
          for(let i=0;i<Math.min(tas.length,5);i++){
            const r=tas[i].getBoundingClientRect();
            out.taInfo.push({i,w:Math.round(r.width),h:Math.round(r.height),ph:tas[i].placeholder||'',aria:tas[i].getAttribute('aria-label')||'',cls:(tas[i].className||'').toString().slice(0,60)});
          }
          out.cedInfo=[];
          for(let i=0;i<Math.min(ceds.length,5);i++){
            const r=ceds[i].getBoundingClientRect();
            out.cedInfo.push({i,w:Math.round(r.width),h:Math.round(r.height),aria:ceds[i].getAttribute('aria-label')||'',cls:(ceds[i].className||'').toString().slice(0,60)});
          }
          return JSON.stringify(out);
        })()
        """
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate", "params": {"expression": js, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 1:
                print("DOM:", str(m.get("result", {}).get("result", {}).get("value", "?"))[:700])
                break

asyncio.run(main())