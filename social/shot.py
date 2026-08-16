#!/usr/bin/env python3
import sys
from playwright.sync_api import sync_playwright

url = sys.argv[1] if len(sys.argv) > 1 else "https://youtube.com/@tonbisaigarage"
out = sys.argv[2] if len(sys.argv) > 2 else "/opt/data/quickkitai_mvp/social/youtube_vps.png"

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path="/opt/data/profiles/swarm/home/.cache/ms-playwright/chromium-1228/chrome-linux64/chrome",
        args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
    )
    page = browser.new_page(viewport={"width": 1280, "height": 800})
    page.goto(url, wait_until="networkidle", timeout=30000)
    page.wait_for_timeout(3000)
    page.screenshot(path=out)
    print(f"SCREENSHOT SAVED: {out}")
    print(f"TITLE: {page.title()}")
    browser.close()
