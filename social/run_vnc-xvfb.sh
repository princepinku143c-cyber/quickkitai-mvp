#!/bin/bash
exec /usr/bin/Xvfb :99 -screen 0 1280x800x24 -ac +extension GLX >/opt/data/quickkitai_mvp/social/vnc_xvfb.log 2>&1