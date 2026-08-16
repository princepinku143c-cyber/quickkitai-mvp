#!/usr/bin/env python3
"""
QuickKitAI - LinkedIn Login (headless, manual type by user via screenshot)
Free, no billing. Saves session to social/auth_state_linkedin.json
"""
import os, time
from playwright.sync_api import sync_playwright

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
AUTH_PATH = os.path.join(OUT_DIR, "auth_state_linkedin.json")
SHOT = os.path.join(OUT_DIR, "linkedin_login_page.png")

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"]
        )
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        page.goto("https://www.linkedin.com/login", wait_until="domcontentloaded", timeout=45000)
        page.screenshot(path=SHOT)
        print(f"LOGIN_PAGE_SHOT:{SHOT}", flush=True)
        print("WAITING_FOR_CREDENTIALS", flush=True)

        # Wait for user to provide credentials (we'll type via another call)
        # Poll for logged-in state up to 8 min
        logged_in = False
        for i in range(96):
            try:
                if page.url.startswith("https://www.linkedin.com/feed") or \
                   page.locator('a[href*="/in/"]').count() > 0:
                    logged_in = True
                    break
            except Exception:
                pass
            time.sleep(5)

        if logged_in:
            context.storage_state(path=AUTH_PATH)
            print(f"LOGIN_SUCCESS:{AUTH_PATH}", flush=True)
        else:
            print("LOGIN_TIMEOUT", flush=True)
        browser.close()

if __name__ == "__main__":
    main()
