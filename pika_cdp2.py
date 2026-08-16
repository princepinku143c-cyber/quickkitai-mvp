import asyncio, json, sys
from playwright.async_api import async_playwright

def log(*a):
    print(*a, flush=True)

async def main():
    async with async_playwright() as p:
        log("step: connect")
        browser = await p.chromium.connect_over_cdp("http://127.0.0.1:9222")
        ctx = browser.contexts[0]
        page = ctx.pages[0]
        cookies = await ctx.cookies()
        names = sorted(c["name"] for c in cookies)
        log("ALL COOKIES:", json.dumps(names))
        log("step: goto accounts.google.com")
        try:
            await asyncio.wait_for(page.goto("https://accounts.google.com", wait_until="domcontentloaded", timeout=40000), timeout=50)
        except Exception as e:
            log("goto err:", str(e)[:300])
        await asyncio.wait_for(page.wait_for_timeout(7000), timeout=15)
        log("URL after goto:", page.url)
        try:
            text = await asyncio.wait_for(page.evaluate("document.body ? document.body.innerText.slice(0,900) : 'NO BODY'"), timeout=15)
            log("BODY:", text.replace("\n", " | ")[:900])
        except Exception as e:
            log("body err:", str(e)[:300])

asyncio.run(main())