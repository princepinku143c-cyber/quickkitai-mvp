import json, urllib.request, asyncio, time

async def main():
    d = json.loads(urllib.request.urlopen("http://127.0.0.1:9222/json/list", timeout=6).read().decode())
    pika = next((t for t in d if "pika" in (t.get("url") or "") and t.get("type") == "page"), None)
    if not pika:
        print("NO_PIKA_TAB"); return
    import websockets
    async with websockets.connect(pika["webSocketDebuggerUrl"], subprotocols=[]) as ws:
        # gather video element sources + any mp4/media links + download-related buttons
        js = """
        (function(){
          const vids=Array.from(document.querySelectorAll('video'));
          let vinfo=[];
          for(const v of vids){
            vinfo.push({src:v.currentSrc||v.src||'',poster:v.poster||'',w:v.videoWidth,h:v.videoHeight});
          }
          // look for any hrefs containing mp4/media/download
          const hrefs=Array.from(document.querySelectorAll('a[href]')).map(a=>a.href).filter(h=>/mp4|media|video|download|cdn|amazonaws/i.test(h)).slice(0,10);
          // find "More" / three-dot buttons on cards
          const threeDots=Array.from(document.querySelectorAll('button,div,span')).filter(e=>(e.getAttribute('aria-label')||'').toLowerCase().includes('more')||(e.getAttribute('aria-label')||'').toLowerCase().includes('download')).slice(0,5).map(e=>e.outerHTML.slice(0,120));
          return JSON.stringify({vinfo,hrefs,threeDots});
        })()
        """
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate", "params": {"expression": js, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 1:
                print("INFO:", str(m.get("result", {}).get("result", {}).get("value", "?"))[:800])
                break

asyncio.run(main())