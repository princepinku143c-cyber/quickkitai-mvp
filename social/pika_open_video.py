import json, urllib.request, asyncio, time

async def main():
    d = json.loads(urllib.request.urlopen("http://127.0.0.1:9222/json/list", timeout=6).read().decode())
    pika = next((t for t in d if "pika" in (t.get("url") or "") and t.get("type") == "page"), None)
    if not pika:
        print("NO_PIKA_TAB"); return
    import websockets
    async with websockets.connect(pika["webSocketDebuggerUrl"], subprotocols=[]) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Page.navigate", "params": {"url": "https://pika.art/library"}}))
        await asyncio.sleep(8)
        # find completed video cards: links/buttons on video items (excluding the one with 99%)
        js = """
        (function(){
          // find video elements or gallery items
          const vids=document.querySelectorAll('video');
          const links=Array.from(document.querySelectorAll('a[href*="/watch"],a[href*="/library/"],a[href*="/video"]'));
          let out={vids:vids.length,links:links.slice(0,5).map(a=>a.href)};
          // first video element clickable?
          if(vids.length){ const r=vids[0].getBoundingClientRect(); out.firstVid={x:Math.round(r.x),y:Math.round(r.y)}; }
          return JSON.stringify(out);
        })()
        """
        await ws.send(json.dumps({"id": 2, "method": "Runtime.evaluate", "params": {"expression": js, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 2:
                print("VIDEOS:", str(m.get("result", {}).get("result", {}).get("value", "?"))[:300])
                break
        # find any completed (non-loading) video item and click center of it via mouse
        js2 = """
        (function(){
          // cards are usually divs containing video or with play icon; skip ones with 99%/ring
          const items=Array.from(document.querySelectorAll('div[class*="item"],div[class*="card"],a[class*="item"]'));
          for(const el of items){
            const t=(el.innerText||'');
            if(t.includes('%')) continue;
            const r=el.getBoundingClientRect();
            if(r.width>150 && r.height>150){ return JSON.stringify({x:Math.round(r.x+r.width/2),y:Math.round(r.y+r.height/2),w:Math.round(r.width)}); }
          }
          return 'NONE';
        })()
        """
        await ws.send(json.dumps({"id": 3, "method": "Runtime.evaluate", "params": {"expression": js2, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 3:
                pt = str(m.get("result", {}).get("result", {}).get("value", "?"))
                print("TARGET:", pt[:150])
                # click it
                import json as _j
                try:
                    p = _j.loads(pt)
                    for ev in ["mousePressed", "mouseReleased"]:
                        await ws.send(_j.dumps({"id": 4, "method": "Input.dispatchMouseEvent", "params": {"type": ev, "x": p["x"], "y": p["y"], "button": "left", "clickCount": 1}}))
                        await asyncio.sleep(0.2)
                    print("CLICKED")
                except Exception as e:
                    print("PARSE_ERR", str(e)[:80])
                break
        await asyncio.sleep(6)
        expr = "JSON.stringify({url:location.href,body:(document.body?document.body.innerText:'').slice(0,250)})"
        await ws.send(json.dumps({"id": 5, "method": "Runtime.evaluate", "params": {"expression": expr, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 5:
                print("AFTER:", str(m.get("result", {}).get("result", {}).get("value", "?"))[:280])
                break

asyncio.run(main())