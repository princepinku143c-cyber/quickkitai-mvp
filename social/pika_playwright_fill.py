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

# Try locator.fill on the visible prompt textarea (input with placeholder "Describe your idea...")
try:
    ta = page.get_by_placeholder("Describe your idea...").first
    ta.click(timeout=8000)
    ta.fill(PROMPT, timeout=10000)
    print("FILL_OK")
except Exception as e:
    print("FILL_ERR:", str(e)[:150])

page.wait_for_timeout(1500)
# verify value
try:
    v = ta.input_value()
    print("VALUE_LEN:", len(v))
except Exception as e:
    try:
        v = page.evaluate("document.querySelector('textarea') ? document.querySelector('textarea').value.length : 0")
        print("VALUE_LEN2:", v)
    except Exception as e2:
        print("VAL_ERR:", str(e2)[:100])

# press Enter to submit
try:
    ta.press("Enter")
    print("ENTER_OK")
except Exception as e:
    print("ENTER_ERR:", str(e)[:100])

page.wait_for_timeout(12000)
body = page.evaluate("document.body ? document.body.innerText.slice(0,300) : ''")
print("BODY:", body[:250])
print("URL:", page.url[:70])
p.stop()