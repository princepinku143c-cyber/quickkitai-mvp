#!/usr/bin/env python3
"""
QuickKitAI — Live Browser (screenshot-based, real browser controls)
URL bar + back/forward/refresh + click-to-tap + command. Simple, works.
"""
import os, threading, queue, time
from flask import Flask, request, jsonify, send_from_directory, render_template_string
from xvfbwrapper import Xvfb
from playwright.sync_api import sync_playwright

OUT = os.path.dirname(os.path.abspath(__file__))
COOKIE_FILE = os.path.join(OUT, "auth_state_linkedin.json")
SHOT = os.path.join(OUT, "live_shot.png")
VW, VH = 1280, 800

app = Flask(__name__)
browser_q = queue.Queue()
BROWSER = None
PAGE = None
worker_alive = False

HTML = """<!DOCTYPE html><html><head><title>QuickKitAI Live Browser</title>
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Segoe UI',sans-serif;background:#f1f3f4;height:100vh;display:flex;flex-direction:column}
#toolbar{background:#2d3136;color:#fff;padding:8px 10px;display:flex;gap:6px;align-items:center;flex-wrap:wrap}
.tbtn{background:#3c4043;border:none;color:#fff;border-radius:6px;width:34px;height:34px;font-size:18px;cursor:pointer}
.tbtn:hover{background:#4a4f54}
#url{flex:1;min-width:160px;padding:8px 14px;border:none;border-radius:20px;background:#fff;font-size:14px;outline:none}
#url:focus{border:2px solid #1a73e8}
#cmd{width:100%;padding:8px 14px;margin-top:6px;border:none;border-radius:20px;font-size:13px;background:#fff;outline:none}
#status{font-size:12px;color:#9ecb9e;margin-left:auto;white-space:nowrap}
.stage{flex:1;overflow:hidden;background:#fff;position:relative;text-align:center}
#shot{max-width:100%;max-height:100%;cursor:crosshair;border:0}
#out{position:absolute;bottom:0;left:0;right:0;background:rgba(0,0,0,.7);color:#0f0;font:11px monospace;padding:6px;max-height:80px;overflow:auto;text-align:left}
</style></head><body>
<div id="toolbar">
  <button class="tbtn" onclick="nav(-1)" title="Back">◀</button>
  <button class="tbtn" onclick="nav(1)" title="Forward">▶</button>
  <button class="tbtn" onclick="upd()" title="Refresh">↻</button>
  <input id="url" placeholder="Search or type a URL…" onkeydown="if(event.key==='Enter')go()">
  <button class="tbtn" onclick="go()" title="Go" style="background:#1a73e8">➤</button>
  <span id="status">connecting</span>
  <input id="cmd" placeholder='CMD: open instagram.com | post "text" | save | login-google' onkeydown="if(event.key==='Enter')send()">
  <input id="typebox" placeholder='✍️ Type here (tap on screen first, then type) — e.g. your username/password' onkeydown="if(event.key==='Enter')sendType()">
  <button class="tbtn" onclick="sendType()" title="Type" style="background:#34a853">✍️</button>
</div>
<div class="stage">
  <img id="shot" src="/live/live_shot.png?t=0" onclick="tap(event)">
  <div id="out"></div>
</div>
<script>
let t=0;
function upd(){t++;document.getElementById('shot').src='/live/live_shot.png?t='+t;document.getElementById('status').textContent='●';}
setInterval(upd,3000);
document.getElementById('status').textContent='live';
function go(){
  let u=document.getElementById('url').value.trim();if(!u)return;
  if(!/^https?:\\/\\//i.test(u) && !/\\.(com|org|net|io|in|co|ai)(\\/.*)?$/i.test(u)) u=u.replace(/\\s+/g,'+');
  post('/api/nav',{url:u});
}
function nav(d){post('/api/history',{dir:d});}
function send(){const c=document.getElementById('cmd').value;post('/api/cmd',{cmd:c});}
function sendType(){const c=document.getElementById('typebox').value;if(!c)return;
  fetch('/api/type',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:c})})
  .then(r=>r.json()).then(d=>{document.getElementById('typebox').value='';document.getElementById('out').textContent='✍️ typed: '+c;setTimeout(upd,1200);});}
function tap(e){const img=document.getElementById('shot');const rec=img.getBoundingClientRect();
  const x=(e.clientX-rec.left)/rec.width;const y=(e.clientY-rec.top)/rec.height;
  document.getElementById('status').textContent='tap';
  document.getElementById('out').textContent='Tap kiya. Ab neeche ✍️ box mein type karo.';
  fetch('/api/tap',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({x:x,y:y})}).then(r=>r.json()).then(()=>setTimeout(upd,800));}
function post(path,body){fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}).then(r=>r.json()).then(d=>{
  if(d.url)document.getElementById('url').value=d.url;
  document.getElementById('out').textContent=JSON.stringify(d).slice(0,400);setTimeout(upd,1000);});}
</script></body></html>"""

def browser_worker():
    global BROWSER, PAGE
    DISPLAY = Xvfb(width=VW, height=VH, colordepth=24)
    DISPLAY.start()
    os.environ["DISPLAY"] = f":{DISPLAY.new_display}"
    BROWSER = sync_playwright().start()
    browser = BROWSER.chromium.launch(headless=False,
        args=["--no-sandbox","--disable-gpu","--disable-dev-shm-usage","--window-size=%dx%d"%(VW,VH)])
    ctx_args = {"user_agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "viewport":{"width":VW,"height":VH}}
    if os.path.exists(COOKIE_FILE):
        ctx_args["storage_state"] = COOKIE_FILE
    ctx = browser.new_context(**ctx_args)
    PAGE = ctx.new_page()
    PAGE.goto("https://www.linkedin.com", wait_until="domcontentloaded", timeout=30000)
    PAGE.screenshot(path=SHOT)
    print("[worker] ready", flush=True)
    while True:
        try:
            item = browser_q.get(timeout=1)
            if item is None: break
            cmd, args, holder = item
            try:
                if cmd == "nav":
                    u = args["url"]
                    if not u.startswith("http"): u = "https://" + u
                    PAGE.goto(u, wait_until="domcontentloaded", timeout=30000)
                    PAGE.screenshot(path=SHOT)
                    holder["result"] = {"status":"ok","url":PAGE.url}
                elif cmd == "history":
                    if args["dir"] == -1: PAGE.go_back()
                    else: PAGE.go_forward()
                    PAGE.screenshot(path=SHOT)
                    holder["result"] = {"status":"ok","url":PAGE.url}
                elif cmd == "open":
                    u = args["url"]
                    PAGE.goto(u, wait_until="domcontentloaded", timeout=30000)
                    PAGE.screenshot(path=SHOT)
                    holder["result"] = {"status":"ok","url":PAGE.url}
                elif cmd == "tap":
                    x,y = args["x"],args["y"]
                    PAGE.mouse.click(int(x*VW), int(y*VH))
                    PAGE.screenshot(path=SHOT)
                    holder["result"] = {"status":"ok","clicked":[int(x*VW),int(y*VH)]}
                elif cmd == "post":
                    text = args["text"]
                    PAGE.fill('div[role="textbox"]', text)
                    PAGE.click('button:has-text("Post")')
                    PAGE.screenshot(path=SHOT)
                    holder["result"] = {"status":"ok"}
                elif cmd == "type":
                    text = args["text"]
                    # Focus current element (after tap) then type
                    try:
                        PAGE.keyboard.type(text, delay=30)
                    except Exception:
                        PAGE.keyboard.insert_text(text)
                    PAGE.screenshot(path=SHOT)
                    holder["result"] = {"status":"ok","typed":text[:30]}
                elif cmd == "key":
                    key = args["key"]
                    PAGE.keyboard.press(key)
                    PAGE.screenshot(path=SHOT)
                    holder["result"] = {"status":"ok","key":key}
                elif cmd == "save":
                    PAGE.context.storage_state(path=COOKIE_FILE)
                    holder["result"] = {"status":"ok","saved":COOKIE_FILE}
                elif cmd == "url":
                    holder["result"] = {"status":"ok","url":PAGE.url}
                elif cmd == "screenshot":
                    PAGE.screenshot(path=SHOT)
                    holder["result"] = {"status":"ok"}
            except Exception as e:
                holder["result"] = {"status":"error","error":str(e)[:200]}
            finally:
                browser_q.task_done()
        except queue.Empty:
            continue

def enqueue(cmd, args):
    holder = {}
    browser_q.put((cmd, args, holder))
    browser_q.join()
    return holder.get("result", {"status":"timeout"})

def start_worker():
    global worker_alive
    if not worker_alive:
        threading.Thread(target=browser_worker, daemon=True).start()
        worker_alive = True
        time.sleep(8)

@app.route("/")
def index():
    start_worker()
    return render_template_string(HTML)

@app.route("/live/live_shot.png")
def live_shot():
    if os.path.exists(SHOT):
        return send_from_directory(OUT, "live_shot.png")
    return "", 404

@app.route("/api/nav", methods=["POST"])
def api_nav():
    d = request.json or {}
    return jsonify(enqueue("nav", {"url":d.get("url","")}))

@app.route("/api/history", methods=["POST"])
def api_history():
    d = request.json or {}
    return jsonify(enqueue("history", {"dir":int(d.get("dir",-1))}))

@app.route("/api/tap", methods=["POST"])
def api_tap():
    d = request.json or {}
    return jsonify(enqueue("tap", {"x":d.get("x",0.5),"y":d.get("y",0.5)}))

@app.route("/api/type", methods=["POST"])
def api_type():
    d = request.json or {}
    return jsonify(enqueue("type", {"text":d.get("text","")}))

@app.route("/api/cmd", methods=["POST"])
def api_cmd():
    d = request.json or {}
    command = d.get("cmd","")
    if command.startswith("open "):
        url = command[5:].strip()
        if "." not in url.split("://")[-1].split("/")[0]: url += ".com"
        if not url.startswith("http"): url = "https://"+url
        return jsonify(enqueue("open", {"url":url}))
    elif command.startswith("post "):
        return jsonify(enqueue("post", {"text":command[5:].strip().strip('"')}))
    elif command == "login-google":
        return jsonify(enqueue("open", {"url":"https://accounts.google.com"}))
    elif command == "save":
        return jsonify(enqueue("save", {}))
    elif command == "url":
        return jsonify(enqueue("url", {}))
    elif command == "screenshot":
        return jsonify(enqueue("screenshot", {}))
    return jsonify({"status":"error","error":"unknown"})

@app.route("/api/status")
def api_status():
    return jsonify({"worker":worker_alive,"cookie":os.path.exists(COOKIE_FILE)})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 6080))
    start_worker()
    print(f"Live Browser on :{port}")
    app.run(host="0.0.0.0", port=port, debug=False, threaded=True)