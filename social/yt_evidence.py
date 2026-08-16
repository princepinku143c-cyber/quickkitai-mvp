import asyncio
from playwright.async_api import async_playwright

BASE = "/opt/data/quickkitai_mvp/social"

async def main():
    p = await async_playwright().start()
    b = await p.chromium.connect_over_cdp("http://127.0.0.1:9222")
    target = None
    for ctx in b.contexts:
        for pg in ctx.pages:
            u = pg.url
            if "accounts.google.com" in u or "signin" in u or "youtube" in u:
                target = pg
                print("TARGET PAGE:", u[:140])
                break
        if target:
            break
    if not target:
        # fallback: last page
        target = b.contexts[0].pages[-1]
        print("fallback page:", target.url)
    await target.bring_to_front()
    await target.wait_for_timeout(2000)
    body = await target.evaluate("() => document.body.innerText.slice(0,600)")
    open(f"{BASE}/yt_evidence.txt", "w").write(body)
    await target.screenshot(path=f"{BASE}/yt_upload_result.png", full_page=False)
    print("SCREENSHOT saved yt_upload_result.png")
    print("BODY:\n", body[:500])
    await p.stop()

asyncio.run(main())
