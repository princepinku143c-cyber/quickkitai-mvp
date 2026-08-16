#!/usr/bin/env python3
"""Launch headful Chrome on DISPLAY :99 with LinkedIn open."""
import os, time
os.environ["DISPLAY"] = ":99"
from playwright.sync_api import sync_playwright

pw = sync_playwright().start()
browser = pw.chromium.launch(headless=False,
    args=["--no-sandbox","--disable-gpu","--disable-dev-shm-usage","--window-size=1280,800"])
ctx = browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                          viewport={"width":1280,"height":800})
page = ctx.new_page()
page.goto("https://www.linkedin.com", wait_until="domcontentloaded", timeout=30000)
print("chrome ready, linkedin loaded", flush=True)
while True:
    time.sleep(3600)
