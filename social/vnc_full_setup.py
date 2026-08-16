#!/usr/bin/env python3
"""
QuickKitAI — True Live VNC (real tap/type/keyboard)
x11vnc + noVNC + Xvfb + Playwright headful Chrome
User gets REAL interactive browser screen - tap, type, edit, everything.
No root needed (apt-get download + dpkg-deb extract trick).
"""
import os, subprocess, time, signal, sys

SOCIAL = os.path.dirname(os.path.abspath(__file__))
VNC_LOCAL = os.path.join(SOCIAL, "vnc_local")
XVFB = "/usr/bin/Xvfb"
X11VNC = os.path.join(VNC_LOCAL, "usr/bin/x11vnc")
NOVNC_DIR = os.path.join(VNC_LOCAL, "usr/share/novnc")
VNC_PORT = 5900
WEB_PORT = 6081  # noVNC web (separate from 6080 screenshot api)

procs = []

def start(cmd, logfile):
    print(f"  ▶ {' '.join(cmd[:4])}...", flush=True)
    log = open(logfile, "w")
    p = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    procs.append(p)
    return p

def main():
    print("=== True Live VNC Setup ===", flush=True)
    # 1. Xvfb display :99 (if not running)
    subprocess.run(["pkill", "-f", "Xvfb :99"], capture_output=True)
    time.sleep(1)
    start([XVFB, ":99", "-screen", "0", "1280x800x24"], os.path.join(SOCIAL, "x11vnc_xvfb.log"))
    time.sleep(2)

    # 2. Playwright headful Chrome on :99 (background launcher)
    #    We reuse live_vnc_chrome worker but it starts its own Xvfb... 
    #    Instead: launch chrome directly on :99 via a small python script
    chrome_script = os.path.join(SOCIAL, "vnc_chrome_launch.py")
    start([os.environ.get("PY", "/opt/data/quickkitai_mvp/.venv/bin/python"), chrome_script],
          os.path.join(SOCIAL, "x11vnc_chrome.log"))
    time.sleep(8)

    # 3. x11vnc on :99
    start([X11VNC, "-display", ":99", "-nopw", "-forever", "-shared", "-quiet",
           "-rfbport", str(VNC_PORT)], os.path.join(SOCIAL, "x11vnc_server.log"))
    time.sleep(3)

    # 4. websockify bridge :6081 -> VNC :5900 (via venv module)
    ws_script = os.path.join(SOCIAL, "ws_bridge.py")
    start([os.environ.get("PY", "/opt/data/quickkitai_mvp/.venv/bin/python"), ws_script],
          os.path.join(SOCIAL, "x11vnc_ws.log"))

    # 5. noVNC static files on :6081
    novnc_script = os.path.join(SOCIAL, "novnc_serve.py")
    start([os.environ.get("PY", "/opt/data/quickkitai_mvp/.venv/bin/python"), novnc_script],
          os.path.join(SOCIAL, "x11vnc_novnc.log"))

    print("=== ALL STARTED. Check logs ===", flush=True)

if __name__ == "__main__":
    main()
    # Keep alive
    try:
        while True: time.sleep(3600)
    except KeyboardInterrupt:
        for p in procs: p.terminate()
