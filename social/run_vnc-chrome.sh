#!/bin/bash
export DISPLAY=:99
exec /opt/data/quickkitai_mvp/.venv/bin/python /opt/data/quickkitai_mvp/social/vnc_chrome_launch.py >/opt/data/quickkitai_mvp/social/vnc_chrome.log 2>&1