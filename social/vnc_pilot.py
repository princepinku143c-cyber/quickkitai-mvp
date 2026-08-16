#!/usr/bin/env python3
"""Launch headful Chrome, x11vnc, websockify, noVNC http — all in one.
TRUE interactive VNC: user can tap/type/edit on real Chrome screen."""
import os, subprocess, time

BASE = os.path.dirname(os.path.abspath(__file__))
VNC_LOCAL = os.path.join(BASE, "vnc_local")
WS_BIN = "/opt/data/quickkitai_mvp/.venv/bin/websockify"
PY = "/opt/data/quickkitai_mvp/.venv/bin/python"

def start(cmd, logname):
    logp = os.path.join(BASE, logname)
    open(logp, "w").close()
    return subprocess.Popen(cmd, stdout=open(logp,"a"), stderr=subprocess.STDOUT)

# 0. Clean old
for pat in ["x11vnc", "websockify", "http.server 6081", "Xvfb :99", "vnc_chrome_launch"]:
    subprocess.run(["pkill","-f",pat], capture_output=True)
time.sleep(2)

# 1. Xvfb :99
xvfb = start(["/usr/bin/Xvfb",":99","-screen","0","1280x800x24","-ac"], "log_xvfb.txt")
time.sleep(2)

# 2. Chrome headful on :99
environ = dict(os.environ); environ["DISPLAY"]=":99"
chrome = start([PY, os.path.join(BASE,"vnc_chrome_launch.py")], "log_chrome.txt")
# NOTE: env must be passed - use Popen directly
chrome = subprocess.Popen([PY, os.path.join(BASE,"vnc_chrome_launch.py")],
    env=environ, stdout=open(os.path.join(BASE,"log_chrome.txt"),"w"), stderr=subprocess.STDOUT)
time.sleep(10)

# 3. x11vnc :99 -> :5900
x11vnc = subprocess.Popen([os.path.join(VNC_LOCAL,"usr/bin/x11vnc"),
    "-display",":99","-nopw","-forever","-shared","-rfbport","5900"],
    stdout=open(os.path.join(BASE,"log_x11vnc.txt"),"w"), stderr=subprocess.STDOUT)
time.sleep(3)

# 4. websockify: noVNC :6081 -> VNC :5900 (serves novnc web files + proxy)
ws = subprocess.Popen([WS_BIN, "6081",
    "--web", os.path.join(VNC_LOCAL,"usr/share/novnc"),
    "127.0.0.1:5900"],
    stdout=open(os.path.join(BASE,"log_ws.txt"),"w"), stderr=subprocess.STDOUT)
time.sleep(4)

print("=== TRUE VNC STARTED ===", flush=True)
print("xvfb:", xvfb.poll() is None, "chrome:", chrome.poll() is None,
      "x11vnc:", x11vnc.poll() is None, "ws:", ws.poll() is None, flush=True)

# keep alive
try:
    while True: time.sleep(3600)
except KeyboardInterrupt:
    for p in [xvfb,chrome,x11vnc,ws]:
        try: p.terminate()
        except: pass