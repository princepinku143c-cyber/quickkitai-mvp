#!/usr/bin/env python3
"""
QuickKitAI - LinkedIn Login via Google (no password shared with me)
Free, no billing. Saves session to social/auth_state_linkedin.json
"""
import os, time
from playwright.sync_api import sync_playwright

OUT = os.path.dirname(os.path.abspath(__file__))
AUTH = os.path.join(OUT, "auth_state_linkedin.json")
SHOT = os.path.join(OUT, "linkedin_google_step.png")

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox","--disable-dev-shm-usage","--disable-gpu"])
        ctx = browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        page = ctx.new_page()
        page.goto("https://www.linkedin.com/login", wait_until="domcontentloaded", timeout=45000)
        time.sleep(3)
        # Click Google button
        clicked = False
        for sel in ['button:has-text("Continue with Google")', 'div:has-text("Google")', 'button:has-text("Google")']:
            try:
                if page.locator(sel).count() > 0:
                    page.locator(sel).first.click()
                    clicked = True
                    print("GOOGLE_CLICKED", flush=True)
                    break
            except Exception:
                pass
        if not clicked:
            print("GOOGLE_BTN_NOT_FOUND", flush=True)
            browser.close()
            return

        # Google login page - wait for user to login (scan QR on phone OR type)
        time.sleep(5)
        page.screenshot(path=SHOT)
        print(f"GOOGLE_PAGE_SHOT:{SHOT}", flush=True)
        print("WAITING_FOR_GOOGLE_LOGIN", flush=True)

        # Poll for LinkedIn logged-in (redirect back)
        logged_in = False
        for i in range(90):  # 7.5 min
            try:
                if page.url.startswith("https://www.linkedin.com/feed") or \
                   page.locator('a[href*="/in/"]').count() > 0:
                    logged_in = True
                    break
            except Exception:
                pass
            time.sleep(5)

        if logged_in:
            ctx.storage_state(path=AUTH)
            print(f"LOGIN_SUCCESS:{AUTH}", flush=True)
        else:
            print("LOGIN_TIMEOUT", flush=True)
        browser.close()

if __name__ == "__main__":
    main()
