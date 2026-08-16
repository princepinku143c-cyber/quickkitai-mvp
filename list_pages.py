import time, sys
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
# Fallback: we use hermes browser tool via subprocess? No - use requests to check page loads + a headless check.
# Simpler: use the existing browser_navigate via hermes is not scriptable here.
# We'll just list pages for manual/agent verification.
PAGES = [
    "overview","ai-chat","analytics","agents","permissions","tasks","crm",
    "workflows","workflow-builder","system","memory","audit","safety",
    "factory","messaging","settings"
]
for p in PAGES:
    print(f"https://dashboard.quickkitai.com/#/{p}")
