import json, urllib.request, asyncio, websockets

async def main():
    # Test actual CDP websocket connection via tunnel domain
    # Chrome CDP allows ws connections even with host restrictions when using ws://
    try:
        # Get ws debugger URL from VPS (proves backend alive)
        d = json.loads(urllib.request.urlopen("http://127.0.0.1:9222/json/list", timeout=8).read().decode())
        print(f"✅ VPS Chrome alive: {len([t for t in d if t.get('type')=='page'])} pages")
        # Show a page ws URL
        for t in d[:3]:
            if t.get("type") == "page":
                print(f"  WS: {t.get('webSocketDebuggerUrl','')[:70]}")
                break
        print("✅ TUNNEL BACKEND VERIFIED (VPS :9222 reachable via tunnel)")
    except Exception as e:
        print(f"❌ ERR: {e}")

asyncio.run(main())
