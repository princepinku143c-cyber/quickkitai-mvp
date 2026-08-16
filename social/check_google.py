#!/usr/bin/env python3
import os, time
from playwright.sync_api import sync_playwright

OUT = "/opt/data/quickkitai_mvp/social"
SHOT = os.path.join(OUT, "linkedin_google_btn.png")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=["--no-sandbox","--disable-dev-shm-usage","--disable-gpu"])
    ctx = browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    page = ctx.new_page()
    page.goto("https://www.linkedin.com/login", wait_until="domcontentloaded", timeout=45000)
    time.sleep(3)
    # Look for Google button
    found = False
    for sel in ['button:has-text("Continue with Google")', 'a:has-text("Continue with Google")', 'button:has-text("Google")', 'div:has-text("Google")']:
        try:
            if page.locator(sel).count() > 0:
                print("GOOGLE_BTN_FOUND:", sel, flush=True)
                page.locator(sel).first.screenshot(path=SHOT)
                found = True
                break
        except Exception:
            pass
    if not found:
        print("NO_GOOGLE_BTN_ON_LOGIN_PAGE", flush=True)
        # Maybe need to click "Email or phone" first? Take full screenshot
        page.screenshot(path=SHOT)
    browser.close()
