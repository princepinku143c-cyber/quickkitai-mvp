#!/usr/bin/env python3
"""websockify bridge: noVNC(6081) -> VNC(5900)"""
import sys, os
sys.path.insert(0, "/opt/data/quickkitai_mvp/.venv/lib/python3.13/site-packages")
from websockify import websockify

websockify.websockify(
    ["websockify", "--web", "/opt/data/quickkitai_mvp/social/vnc_local/usr/share/novnc",
     "6081", "127.0.0.1:5900"]
)
