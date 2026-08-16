#!/usr/bin/env python3
"""
QuickKitAI — Live Chrome System (noVNC + Playwright)
Free, no root. Gives user a browser link to control a live Chrome session.
Both user and agent see the same screen. Session persists via cookie file.
"""
import os, sys, time, threading, subprocess, json
from flask import Flask, render_template_string, request, jsonify, send_from_directory

OUT = os.path.dirname(os.path.abspath(__file__))
NOVNC_DIR = os.path.join(OUT, "novnc")
AUTH_DIR = OUT
COOKIE_FILE = os.path.join(AUTH_DIR, "auth_state_linkedin.json")

app = Flask(__name__)

# Global browser state
BROWSER = None
CONTEXT = None
PAGE = None
LOCK = threading.Lock()

HTML = """
<!DOCTYPE html>
<html><head><title>QuickKitAI Live Chrome</title></head>
<body style="margin:0;font-family:sans-serif">
<h2>QuickKitAI Live Chrome</h2>
<iframe src="/novnc/" style="width:100%;height:80vh;border:1px solid #ccc"></iframe>
<div style="padding:10px">
  <input id="cmd" placeholder="Command: open linkedin, post 'text', screenshot" style="width:60%">
  <button onclick="send()">Run</button>
  <pre id="out"></pre>
</div>
<script>
function send(){
  const c=document.getElementById('cmd').value;
  fetch('/api/cmd',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({cmd:c})})
   .then(r=>r.json()).then(d=>{document.getElementById('out').textContent=JSON.stringify(d,null,2)});
}
</script>
</body></html>
"""

def ensure_browser():
    global BROWSER, CONTEXT, PAGE
    with LOCK:
        if BROWSER is None:
            from playwright.sync_api import sync_playwright
            BROWSER = sync_playwright().start()
            browser = BROWSER.chromium.launch(headless=True, args=["--no-sandbox","--disable-dev-shm-usage","--disable-gpu"])
            ctx_args = {"user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}
            if os.path.exists(COOKIE_FILE):
                ctx_args["storage_state"] = COOKIE_FILE
            CONTEXT = browser.new_context(**ctx_args)
            PAGE = CONTEXT.new_page()
            PAGE.goto("https://www.linkedin.com", wait_until="domcontentloaded", timeout=30000)
    return PAGE

@app.route("/")
def index():
    return render_template_string(HTML)

@app.route("/novnc/<path:path>")
def novnc(path):
    return send_from_directory(NOVNC_DIR, path)

@app.route("/api/cmd", methods=["POST"])
def cmd():
    data = request.json or {}
    command = data.get("cmd", "")
    page = ensure_browser()
    result = {"cmd": command, "status": "ok"}
    try:
        if command.startswith("open "):
            url = command[5:].strip()
            if not url.startswith("http"):
                url = "https://" + url
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            result["url"] = page.url
        elif command.startswith("post "):
            text = command[5:].strip().strip('"')
            # Try LinkedIn post box
            page.fill('div[role="textbox"]', text)
            page.click('button:has-text("Post")')
            result["posted"] = text
        elif command == "screenshot":
            shot = os.path.join(OUT, "live_shot.png")
            page.screenshot(path=shot)
            result["shot"] = shot
        elif command == "save":
            CONTEXT.storage_state(path=COOKIE_FILE)
            result["saved"] = COOKIE_FILE
        elif command == "url":
            result["url"] = page.url
    except Exception as e:
        result["status"] = "error"
        result["error"] = str(e)[:200]
    return jsonify(result)

@app.route("/api/status")
def status():
    return jsonify({"browser": BROWSER is not None, "cookie": os.path.exists(COOKIE_FILE)})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 6080))
    print(f"Live Chrome server starting on :{port}")
    app.run(host="0.0.0.0", port=port, debug=False, threaded=True)
