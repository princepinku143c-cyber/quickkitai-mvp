import json, urllib.request, asyncio, time, sys

async def main():
    from playwright.async_api import async_playwright
    VPS = "127.0.0.1:9222"
    VIDEO = "/opt/data/quickkitai_mvp/social/qk_pika_audio_agent.mp4"
    TITLE = "AI Agents Run Your Business 24/7 🤖 | QuickKit AI"
    DESC = """Imagine a team that never sleeps. AI agents can run your business 24/7 — answering customer questions, booking orders, sending follow-ups, and handling repetitive tasks automatically. No missed calls, no late replies, no manual copy-paste work.

QuickKit AI helps small businesses and solopreneurs build their own AI workforce in minutes — no coding required. Sales, support, and operations keep running in the background while you focus on what actually moves the needle.

🚀 Try QuickKit AI free: https://quickkitai.com
📺 Subscribe for more AI automation tips: @HelioBubb

#AI #Automation #BusinessGrowth #AITrends2026 #Shorts"""
    TAGS = "ai agents, ai automation, ai for business, business automation, artificial intelligence, ai tools, automation 2026, ai workflow, ai workforce, small business tools, solopreneur, no code ai, quickkit ai, ai shorts, productivity"

    def log(m):
        print(m, flush=True)

    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp(f"http://{VPS}")
        ctx = browser.contexts[0]
        log(f"Existing contexts: {len(browser.contexts)}")
        page = await ctx.new_page()
        await page.goto("https://studio.youtube.com/channel/UCOjPRJfxLEp_PR-pLtSuvsA/videos/upload", wait_until="load", timeout=120000)
        time.sleep(12)
        try:
            login_state = await page.evaluate("JSON.stringify({url:location.href, loggedin: document.cookie.indexOf('SAPISID')>-1})")
            log("LOGIN_STATE: " + login_state)
        except Exception as e:
            log("CHECK_ERR " + str(e)[:80])
        if "studio.youtube.com" in page.url and "signin" not in page.url:
            log("→ On upload page, logged in")
            try:
                async with page.expect_file_chooser(timeout=15000) as fc_info:
                    await page.get_by_text("SELECT FILES", ignore_case=True).click(timeout=8000)
                fc = await fc_info.value
                await fc.set_files(VIDEO)
                log("→ video selected via file chooser")
            except Exception as e:
                log("FILECHOOSER_ERR " + str(e)[:100])
                try:
                    await page.set_input_files('input[type="file"]', VIDEO, timeout=10000)
                    log("→ video selected (direct)")
                except Exception as e2:
                    log("FILE_ERR2 " + str(e2)[:100])
            time.sleep(45)
            try:
                await page.fill('textarea[aria-label="Title"]', TITLE, timeout=20000)
                log("→ title filled")
            except Exception as e:
                log("TITLE_ERR " + str(e)[:80])
            try:
                await page.fill('textarea[aria-label="Description"]', DESC, timeout=20000)
                log("→ desc filled")
            except Exception as e:
                log("DESC_ERR " + str(e)[:80])
            try:
                await page.fill('textarea[aria-label="Tags"]', TAGS, timeout=20000)
                log("→ tags filled")
            except Exception as e:
                log("TAGS_ERR " + str(e)[:80])
            time.sleep(3)
            for label in ["Save as draft", "Draft", "Save draft"]:
                try:
                    btn = page.get_by_text(label, exact=False).first
                    if await btn.count() > 0:
                        await btn.click(timeout=8000)
                        log(f"→ clicked {label}")
                        break
                except Exception as e:
                    pass
            time.sleep(5)
            await page.screenshot(path="/opt/data/quickkitai_mvp/social/yt_upload_result3.png")
            log("SCREENSHOT_SAVED")
        else:
            log("→ NOT on upload page: " + page.url)
            await page.screenshot(path="/opt/data/quickkitai_mvp/social/yt_upload_result3.png")
        await browser.close()

asyncio.run(main())

