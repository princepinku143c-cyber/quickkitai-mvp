import json, urllib.request, asyncio, time

async def main():
    from playwright.async_api import async_playwright
    VPS = "127.0.0.1:9222"
    VIDEO = "/opt/data/quickkitai_mvp/social/qk_pika_audio_agent.mp4"
    THUMB = "/opt/data/quickkitai_mvp/social/thumb_v2.png"
    TITLE = "AI Agents Run Your Business 24/7 🤖 | QuickKit AI"
    DESC = """Imagine a team that never sleeps. AI agents can run your business 24/7 — answering customer questions, booking orders, sending follow-ups, and handling repetitive tasks automatically. No missed calls, no late replies, no manual copy-paste work.

QuickKit AI helps small businesses and solopreneurs build their own AI workforce in minutes — no coding required. Sales, support, and operations keep running in the background while you focus on what actually moves the needle.

🚀 Try QuickKit AI free: https://quickkitai.com
📺 Subscribe for more AI automation tips: @HelioBubb

#AI #Automation #BusinessGrowth #AITrends2026 #Shorts"""
    TAGS = "ai agents, ai automation, ai for business, business automation, artificial intelligence, ai tools, automation 2026, ai workflow, ai workforce, small business tools, solopreneur, no code ai, quickkit ai, ai shorts, productivity"

    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp(f"http://{VPS}")
        ctx = browser.contexts[0]
        page = await ctx.new_page()
        print("→ navigate studio upload")
        await page.goto("https://studio.youtube.com/channel/UCOjPRJfxLEp_PR-pLtSuvsA/videos/upload", wait_until="load", timeout=120000)
        time.sleep(15)
        # file input
        try:
            await page.set_input_files('input[type=file]', VIDEO)
            print("→ video selected")
        except Exception as e:
            print("FILE_ERR", e)
        time.sleep(30)  # wait for processing
        # title
        try:
            await page.fill('textarea[aria-label="Title"]', TITLE, timeout=15000)
            print("→ title filled")
        except Exception as e:
            print("TITLE_ERR", e)
        # description
        try:
            await page.fill('textarea[aria-label="Description"]', DESC, timeout=15000)
            print("→ desc filled")
        except Exception as e:
            print("DESC_ERR", e)
        # tags
        try:
            await page.fill('textarea[aria-label="Tags"]', TAGS, timeout=15000)
            print("→ tags filled")
        except Exception as e:
            print("TAGS_ERR", e)
        time.sleep(3)
        # scroll to find draft/save button
        # YouTube: "Save as draft" or "Next" then "Save as draft"
        for label in ["Save as draft", "Draft", "NEXT", "Next"]:
            try:
                btn = page.get_by_text(label, exact=False).first
                if await btn.count() > 0:
                    await btn.click(timeout=5000)
                    print(f"→ clicked {label}")
                    break
            except Exception as e:
                pass
        time.sleep(5)
        print("DONE - check studio drafts")
        await page.screenshot(path="/opt/data/quickkitai_mvp/social/yt_draft_state.png")
        await browser.close()

asyncio.run(main())
