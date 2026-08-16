#!/bin/bash
exec /opt/data/quickkitai_mvp/.venv/bin/websockify 6081 --web /opt/data/quickkitai_mvp/social/vnc_local/usr/share/novnc 127.0.0.1:5900 >/opt/data/quickkitai_mvp/social/vnc_ws.log 2>&1