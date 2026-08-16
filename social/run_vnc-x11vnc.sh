#!/bin/bash
export LD_LIBRARY_PATH=/opt/data/quickkitai_mvp/social/vnc_local/usr/lib/x86_64-linux-gnu
exec /opt/data/quickkitai_mvp/social/vnc_local/usr/bin/x11vnc -display :99 -nopw -forever -shared -rfbport 5900 >/opt/data/quickkitai_mvp/social/vnc_x11vnc.log 2>&1