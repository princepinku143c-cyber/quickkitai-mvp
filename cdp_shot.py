from playwright.sync_api import sync_playwright
import time, os

VPS_CDP = "http://127.0.0.1:9222"
DASH_URL = "https://furnishings-verbal-august-injuries.trycloudflare.com"
OUT = "/opt/data/quickkitai_mvp/cdp_dashboard.png"

with sync_playwright() as p:
    b = p.chromium.connect_over_cdp(VPS_CDP)
    ctx = b.contexts[0] if b.contexts else b.new_context(viewport={"width": 1366, "height": 768})
    pg = ctx.new_page()
    pg.goto(DASH_URL, wait_until="networkidle", timeout=30000)
    time.sleep(6)
    pg.screenshot(path=OUT, full_page=False)
    print("CDP_SHOT_OK")
    b.close()
print("SIZE:", os.path.getsize(OUT))
