#!/bin/bash
# Uptime Kuma setup + monitor + notification
set -e
KUMA="http://localhost:3001"

# 1. Check if already setup
STATUS=$(curl -s $KUMA/api/setup/status)
if echo "$STATUS" | grep -q '"status":1'; then
  echo "ALREADY_SETUP"
  JWT=$(curl -s -X POST $KUMA/api/auth/login -H "Content-Type: application/json" -d '{"username":"admin","password":"QuickKitAI2026!"}' | python3 -c "import sys,json;print(json.load(sys.stdin).get('jwt',''))" 2>/dev/null)
else
  # First-time setup
  curl -s -X POST $KUMA/api/setup -H "Content-Type: application/json" -d '{"username":"admin","password":"QuickKitAI2026!","title":"QuickKitAI"}' >/dev/null
  JWT=$(curl -s -X POST $KUMA/api/auth/login -H "Content-Type: application/json" -d '{"username":"admin","password":"QuickKitAI2026!"}' | python3 -c "import sys,json;print(json.load(sys.stdin).get('jwt',''))" 2>/dev/null)
fi
echo "JWT_LEN: ${#JWT}"

# 2. Create notification (Hermes chat / or internal)
# Skip Telegram (user said skip). Use "notification via webhook to our own monitor"
NOTIF=$(curl -s -X POST $KUMA/api/add-notification -H "Content-Type: application/json" -H "Authorization: Bearer $JWT" -d '{
  "name":"QuickKitAI Internal",
  "active":true,
  "isDefault":true,
  "type":"webhook",
  "config":{
    "url":"http://172.17.0.1:9001/exec",
    "contentType":"application/json",
    "body":"{\"command\":\"echo KUMA_ALERT: {{msg}}\"}"
  }
}' | python3 -c "import sys,json;print(json.load(sys.stdin).get('notification_id','ERR'))" 2>/dev/null)
echo "NOTIF_ID: $NOTIF"

# 3. Create monitors for core services
for svc in "Dashboard|https://dash.quickkitai.com" "CRM|https://crm.quickkitai.com/healthz" "n8n|http://localhost:5678/healthz" "Kuma|http://localhost:3001" "AgentMgr|http://localhost:8087/health"; do
  NAME=$(echo $svc | cut -d'|' -f1)
  URL=$(echo $svc | cut -d'|' -f2)
  R=$(curl -s -X POST $KUMA/api/add-monitor -H "Content-Type: application/json" -H "Authorization: Bearer $JWT" -d "{
    \"name\":\"$NAME\",
    \"type\":\"http\",
    \"url\":\"$URL\",
    \"interval\":60,
    \"notificationIDList\":[\"$NOTIF\"]
  }" | python3 -c "import sys,json;d=json.load(sys.stdin);print('OK' if d.get('ok') else d.get('msg','?'))" 2>/dev/null)
  echo "  $NAME: $R"
done
echo "DONE"