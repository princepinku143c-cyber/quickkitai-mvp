#!/bin/bash
apt-get update >/dev/null 2>&1
apt-get install -y chromium-browser > /tmp/chromium_install.log 2>&1
echo "EXIT=$?" >> /tmp/chromium_install.log
which chromium-browser >> /tmp/chromium_install.log 2>&1 || echo "NO_BIN" >> /tmp/chromium_install.log
