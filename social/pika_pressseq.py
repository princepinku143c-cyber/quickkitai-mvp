import time
from playwright.sync_api import sync_playwright

PROMPT = "Cinematic product ad for an AI business platform: sleek futuristic dashboard with glowing blue robot assistant, chat bubbles showing lead capture, CRM pipeline cards, deep navy background with electric blue purple gradient glow, smooth camera pan, premium corporate style"

p = sync_playwright().start()
b = p.chromium.connect_over_cdp("http://127.0.0.1:9222")
ctx = b.contexts[0] if b.contexts else b.new_context()
page = None
for pg in ctx.pages:
    if "pika" in (pg.url or ""):
        page = pg
        break
if not page:
    page = ctx.new_page()
    page.goto("https://pika.art/all", timeout=30000)
    page.wait_for_timeout(5000)

page.on("dialog", lambda d: d.dismiss())
page.wait_for_timeout(2000)

# Select the visible prompt textarea by class (w-full ... bg-transparent)
try:
    ta = page.locator("textarea.w-full.resize-none").first
    print("FOUND:", ta.count())
    ta.click(timeout=8000)
    print("CLICK_OK")
    ta.press_sequentially(PROMPT, delay=5, timeout=30000)
    print("TYPE_OK")
except Exception as e:
    print("ERR:", str(e)[:200])

page.wait_for_timeout(1500)
try:
    v = page.evaluate("(()=>{const t=document.querySelector('textarea.w-full.resize-none');return t?t.value.length:0})()")
    print("VALUE_LEN:", v)
except Exception as e:
    print("VAL_ERR:", str(e)[:100])

# press Enter to submit
try:
    page.keyboard.press("Enter")
    print("ENTER_OK")
except Exception as e:
    print("ENTER_ERR:", str(e)[:100])

page.wait_for_timeout(15000)
body = page.evaluate("document.body ? document.body.innerText.slice(0,350) : ''")
print("BODY:", body[:300])
print("URL:", page.url[:70])
p.stop()