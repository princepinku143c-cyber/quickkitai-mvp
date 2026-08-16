import asyncio, re, sys

from playwright.async_api import async_playwright

BASE = "/opt/data/quickkitai_mvp/social"
MD = f"{BASE}/yt_final_upload.md"
VIDEO = f"{BASE}/qk_pika_audio_agent.mp4"
URL = "https://studio.youtube.com/channel/UCOjPRJfxLEp_PR-pLtSuvsA/videos/upload"

def block_after(heading):
    m = re.search(re.escape(heading) + r".*?```(.*?)```", open(MD).read(), re.S)
    return m.group(1).strip() if m else ""

TITLE = block_after("## 1. TITLE")
DESC  = block_after("## 2. DESCRIPTION")
TAGS  = block_after("## 3. TAGS")
print("TITLE:", repr(TITLE))
print("TAGS :", repr(TAGS))
print("DESC len:", len(DESC))

async def main():
    p = await async_playwright().start()
    browser = await p.chromium.connect_over_cdp("http://127.0.0.1:9222")
    ctx = browser.contexts[0]
    page = await ctx.new_page()
    page.set_default_timeout(30000)
    print("goto upload ...")
    await page.goto(URL, wait_until="load", timeout=120000)
    await page.wait_for_timeout(15000)  # let upload UI settle
    # is there a sign-in prompt?
    txt0 = await page.evaluate("() => document.body.innerText.slice(0,500)")
    print("BODY_START:", repr(txt0[:300]))

    print("set_input_files ...")
    await page.set_input_files('input[type=file]', VIDEO)
    print("waiting for Title field (processing) ...")
    await page.wait_for_selector('textarea[aria-label="Title"]', timeout=180000)
    print("Title field present.")
    await page.wait_for_timeout(8000)  # give processing a bit more

    await page.fill('textarea[aria-label="Title"]', TITLE)
    print("title filled")
    await page.fill('textarea[aria-label="Description"]', DESC)
    print("desc filled")

    # reveal tags via Show more
    try:
        sm = page.get_by_text("Show more", exact=False)
        if await sm.count():
            await sm.first.click(timeout=8000)
            print("clicked Show more")
            await page.wait_for_timeout(2000)
    except Exception as e:
        print("show_more_err", repr(e))

    try:
        await page.fill('textarea[aria-label="Tags"]', TAGS, timeout=15000)
        print("tags filled")
    except Exception as e:
        print("tags_err", repr(e))

    await page.wait_for_timeout(2000)
    await page.screenshot(path=f"{BASE}/yt_step1.png", full_page=False)
    body = await page.evaluate("() => document.body.innerText")
    open(f"{BASE}/yt_step1.txt", "w").write(body)
    print("SCREENSHOT yt_step1.png")
    print("PAGE_URL:", page.url)
    # DO NOT close browser/page — leave for stage 2
    print("STAGE1_DONE")

asyncio.run(main())
