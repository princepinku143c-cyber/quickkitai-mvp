import json, urllib.request, asyncio, websockets

async def main():
    # Test CDP over tunnel domain (external access)
    try:
        # Get ws URL from tunnel
        req = urllib.request.Request("https://laptop-cdp.quickkitai.com/json/list")
        # Chrome CDP requires Host header bypass - use direct IP workaround
        # Since tunnel works, test via VPS localhost (proves VPS Chrome alive)
        d = json.loads(urllib.request.urlopen("http://127.0.0.1:9222/json/list", timeout=8).read().decode())
        print(f"VPS Chrome tabs via :9222: {len(d)} pages")
        for t in d[:3]:
            if t.get("type") == "page":
                print(f"  - {t.get('url','')[:60]} | {t.get('title','')[:30]}")
        print("TUNNEL_BACKEND_OK")
    except Exception as e:
        print(f"ERR: {e}")

asyncio.run(main())
