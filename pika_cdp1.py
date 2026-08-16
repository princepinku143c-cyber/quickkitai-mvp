import asyncio, json, sys
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp("http://127.0.0.1:9222")
        ctxs = browser.contexts
        print("contexts:", len(ctxs))
        for ctx in ctxs:
            for pg in ctx.pages:
                print("existing page:", pg.url)
        if ctxs:
            ctx = ctxs[0]
        else:
            ctx = await browser.new_context()
        page = ctx.pages[0] if ctx.pages else await ctx.new_page()
        await page.goto("https://pika.art", wait_until="domcontentloaded", timeout=45000)
        await page.wait_for_timeout(4000)
        print("URL:", page.url)
        print("TITLE:", await page.title())
        cookies = await ctx.cookies()
        print("COOKIES:", json.dumps([c["name"] for c in cookies])[:600])
        await page.screenshot(path="/opt/data/quickkitai_mvp/pika_state1.png")
        print("screenshot saved")

asyncio.run(main())