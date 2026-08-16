#!/usr/bin/env bash
# QuickKitAI — Grafana Telegram alert provisioning helper
set -euo pipefail
GRAFANA="http://127.0.0.1:3030"
AUTH="admin:admin123"
python3 - <<'PY'
import requests, base64
from requests.auth import HTTPBasicAuth
base='http://127.0.0.1:3030'
auth=HTTPBasicAuth('admin','admin123')
headers={'Content-Type':'application/json'}
payload={
  "name":"QuickKitAI Alerts",
  "type":"telegram",
  "sendReminder":True,
  "frequency":"5m",
  "disableResolveMessage":False,
  "settings":{
    "bottoken":"REPLACE_WITH_TELEGRAM_BOT_TOKEN",
    "chatid":"-1002399292695",
    "parse_mode":"MarkdownV2",
    "message":"*Alert:* {{ .Status }} {{ .Labels.alertname }}\n{{ .Annotations.summary }}"
  }
}
r=requests.post(f"{base}/api/alert-notifications",auth=auth,headers=headers,json=payload,timeout=15)
print('status',r.status_code)
print(r.text[:500])
PY
