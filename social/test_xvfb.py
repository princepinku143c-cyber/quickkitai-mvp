
import os
from xvfbwrapper import Xvfb
vdisplay = Xvfb(width=1280, height=800, colordepth=24)
vdisplay.start()
disp = ":%d" % vdisplay.new_display
os.environ["DISPLAY"] = disp
print("DISPLAY", disp)
from playwright.sync_api import sync_playwright
p = sync_playwright().start()
browser = p.chromium.launch(headless=False, args=["--no-sandbox","--disable-gpu","--disable-dev-shm-usage"])
page = browser.new_page()
page.goto("https://www.linkedin.com", wait_until="domcontentloaded", timeout=30000)
page.screenshot(path="/opt/data/quickkitai_mvp/social/xvfb_test.png")
print("XVFB_CHROME_OK", page.title())
browser.close()
p.stop()
vdisplay.stop()
