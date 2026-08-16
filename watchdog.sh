#!/bin/bash
export PATH=$PATH:~/.npm-global/bin:/opt/data/bin
# Restart any qkai-* process that died
for p in qkai-dashboard qkai-agentmgr qkai-tunnel; do
  # Use pm2 pid to reliably check if process is running (returns PID if online)
  if ! pm2 pid "$p" >/dev/null 2>&1; then
    pm2 restart "$p" >/dev/null 2>&1 || pm2 start "$p" >/dev/null 2>&1
    # Only attempt Telegram alert if credential files exist
    if [ -f /opt/data/quickkitai_mvp/vault/tg_token ] && [ -f /opt/data/quickkitai_mvp/vault/tg_chat ]; then
      curl -s "https://api.telegram.org/bot$(cat /opt/data/quickkitai_mvp/vault/tg_token)/sendMessage?chat_id=$(cat /opt/data/quickkitai_mvp/vault/tg_chat)&text=⚠️ $p crashed, auto-restarted" >/dev/null 2>&1
    fi
  fi
done
