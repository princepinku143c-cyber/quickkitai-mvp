from playwright.sync_api import sync_playwright
import time, os
URL = "https://furnishings-verbal-august-injuries.trycloudflare.com"
with sync_playwright() as p:
    b = p.chromium.launch(headless=False, args=["--no-sandbox","--disable-dev-shm-usage","--disable-gpu"])
    pg = b.new_page(viewport={"width": 1366, "height": 768})
    pg.goto(URL, wait_until="networkidle", timeout=30000)
    time.sleep(6)
    pg.screenshot(path="/opt/data/quickkitai_mvp/local_render_test.png", full_page=False)
    print("LOCAL_OK")
    b.close()
print("SIZE:", os.path.getsize("/opt/data/quickkitai_mvp/local_render_test.png"))
