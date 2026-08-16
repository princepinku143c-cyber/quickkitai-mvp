#!/opt/data/quickkitai_mvp/.venv/bin/python
"""
QuickKitAI /live/ - Simple browser-shaped live view (no VNC complexity).
- Streams screenshot of Chrome on :99 (CDP)
- URL bar + back/forward/refresh/go
- Click-to-tap (relative coords -> real Chrome click via CDP)
No root needed. Run under PM2.
"""
import os, io, time, json, threading, base64
from flask import Flask, Response, request, send_file
from playwright.sync_api import sync_playwright

VDISPLAY = ":99"
VW, VH = 1366, 768
BROWSER = None
PAGE = None
LOCK = threading.Lock()

app = Flask(__name__)

def get_page():
    global BROWSER, PAGE
    with LOCK:
        if BROWSER is None:
            p = sync_playwright().start()
            BROWSER = p.chromium.launch(
                headless=False,
                args=[f"--display={VDISPLAY}", "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage",
                      f"--window-size={VW},{VH}"])
            ctx = BROWSER.contexts[0] if BROWSER.contexts else BROWSER.new_context()
            PAGE = ctx.new_page()
            PAGE.set_viewport_size({"width": VW, "height": VH})
            PAGE.goto("https://www.google.com", timeout=30000)
        return PAGE

@app.route("/live/")
def index():
    return """<!DOCTYPE html><html><head><title>QuickKitAI Live</title>
<style>body{margin:0;font-family:sans-serif;background:#0d1117;color:#fff}
.bar{display:flex;gap:6px;padding:8px;background:#161b22;border-bottom:1px solid #30363d}
.bar input{flex:1;padding:8px;border:1px solid #30363d;border-radius:6px;background:#0d1117;color:#fff}
.bar button{padding:8px 12px;border:1px solid #30363d;border-radius:6px;background:#21262d;color:#fff;cursor:pointer}
#shot{width:100%;display:block;cursor:crosshair}
</style></head><body>
<div class="bar">
<button onclick="nav('back')">◀</button>
<button onclick="nav('forward')">▶</button>
<button onclick="nav('reload')">↻</button>
<input id="url" placeholder="type url and press Enter" onkeydown="if(event.key==='Enter')go()">
<button onclick="go()">➤ Go</button>
</div>
<img id="shot" src="/live/shot?t=0" onclick="tap(event)">
<script>
function go(){const u=document.getElementById('url').value;if(!u.startsWith('http'))u='https://'+u;
fetch('/live/cmd',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({cmd:'open',arg:u}}).then(r=>r.json()).then(d=>{document.getElementById('url').value=d.url||u;refresh()})}
function nav(a){fetch('/live/cmd',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({cmd:a})});refresh()}
function tap(e){const r=e.target.getBoundingClientRect();const x=(e.clientX-r.left)/r.width;const y=(e.clientY-r.top)/r.height;
fetch('/live/tap',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({x,y})});refresh()}
function refresh(){document.getElementById('shot').src='/live/shot?t='+Date.now()}
setInterval(refresh,3000);
</script></body></html>"""

@app.route("/live/shot")
def shot():
    try:
        page = get_page()
        buf = page.screenshot()
        return Response(buf, mimetype="image/png")
    except Exception as e:
        return Response(f"err {e}".encode(), mimetype="text/plain")

@app.route("/live/cmd", methods=["POST"])
def cmd():
    data = request.json
    c = data.get("cmd")
    page = get_page()
    try:
        if c == "open":
            page.goto(data.get("arg"), timeout=30000)
        elif c == "back":
            page.go_back()
        elif c == "forward":
            page.go_forward()
        elif c == "reload":
            page.reload()
        time.sleep(1.5)
        return {"url": page.url}
    except Exception as e:
        return {"url": page.url, "err": str(e)}

@app.route("/live/tap", methods=["POST"])
def tap():
    data = request.json
    x, y = data.get("x"), data.get("y")
    page = get_page()
    try:
        page.mouse.click(int(x * VW), int(y * VH))
        return {"ok": True}
    except Exception as e:
        return {"ok": False, "err": str(e)}

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=6080, threaded=True)
