#!/usr/bin/env python3
"""Create 3 real n8n workflows via API and activate them."""
import json, urllib.request, os, sys

N8N_URL = "http://200.97.174.111:5678"
API_KEY = json.load(open("/opt/data/quickkitai_mvp/vault/credentials.json"))["n8n"]["api_key"]
H = {"X-N8N-API-KEY": API_KEY, "Content-Type": "application/json"}

def post(path, data):
    req = urllib.request.Request(f"{N8N_URL}{path}", data=json.dumps(data).encode(), headers=H, method="POST")
    try:
        r = urllib.request.urlopen(req, timeout=15)
        return json.loads(r.read().decode())
    except Exception as e:
        return {"error": str(e)}

def activate(wf_id):
    req = urllib.request.Request(f"{N8N_URL}/api/v1/workflows/{wf_id}/activate", data=b"{}", headers=H, method="POST")
    try:
        r = urllib.request.urlopen(req, timeout=15)
        return json.loads(r.read().decode())
    except Exception as e:
        return {"error": str(e)}

# Workflow 1: CRM Lead Enrichment & Twenty Sync (webhook)
wf1 = {
  "name": "QuickKitAI — CRM Lead Sync",
  "nodes": [
    {"parameters": {"httpMethod": "POST", "path": "new-lead", "responseMode": "onReceived"},
     "name": "Webhook (New Lead)", "type": "n8n-nodes-base.webhook", "typeVersion": 2, "position": [250, 300], "webhookId": "qkai-new-lead"},
    {"parameters": {"url": "https://crm.quickkitai.com/graphql", "authentication": "genericCredentialType",
      "genericAuthType": "httpHeaderAuth", "sendHeaders": True,
      "headerParameters": {"parameters": [{"name": "Authorization", "value": "=Bearer {{ $env.CRM_API_KEY }}"},
                                          {"name": "Content-Type", "value": "application/json"}]},
      "sendBody": True, "specifyBody": "json",
      "jsonBody": "={{ JSON.stringify({ query: 'mutation($i:CompanyCreateInput!){createCompany(input:$i){id name}}', variables: { i: { name: $json.name, domainName: $json.domain } } }) }}", "options": {}},
     "name": "Create in Twenty CRM", "type": "n8n-nodes-base.httpRequest", "typeVersion": 4.2, "position": [500, 300]},
    {"parameters": {"url": "http://172.17.0.1:9001/exec", "sendBody": True, "specifyBody": "json",
      "jsonBody": "={{ JSON.stringify({ command: 'echo LEAD_RECEIVED ' + $json.name }) }}", "options": {}},
     "name": "Notify Agent Manager", "type": "n8n-nodes-base.httpRequest", "typeVersion": 4.2, "position": [750, 300]}
  ],
  "connections": {"Webhook (New Lead)": {"main": [[{"node": "Create in Twenty CRM", "type": "main", "index": 0}]]},
                  "Create in Twenty CRM": {"main": [[{"node": "Notify Agent Manager", "type": "main", "index": 0}]]}},
  "settings": {"executionOrder": "v1"}
}

# Workflow 2: Agent Health Monitor (cron every 5 min)
wf2 = {
  "name": "QuickKitAI — Agent Health Monitor",
  "nodes": [
    {"parameters": {"rule": {"interval": [{"field": "minutes", "minutesInterval": 5}]}},
     "name": "Every 5min", "type": "n8n-nodes-base.scheduleTrigger", "typeVersion": 1.1, "position": [250, 300]},
    {"parameters": {"url": "http://127.0.0.1:8087/health", "sendHeaders": False, "options": {}},
     "name": "Check Agent Manager Health", "type": "n8n-nodes-base.httpRequest", "typeVersion": 4.2, "position": [500, 300]},
    {"parameters": {"url": "http://172.17.0.1:9001/exec", "sendBody": True, "specifyBody": "json",
      "jsonBody": "={{ JSON.stringify({ command: 'echo AGENT_HEALTH ' + $json.agents_running + '/' + $json.agents_total }) }}", "options": {}},
     "name": "Log to Agent Manager", "type": "n8n-nodes-base.httpRequest", "typeVersion": 4.2, "position": [750, 300]}
  ],
  "connections": {"Every 5min": {"main": [[{"node": "Check Agent Manager Health", "type": "main", "index": 0}]]},
                  "Check Agent Manager Health": {"main": [[{"node": "Log to Agent Manager", "type": "main", "index": 0}]]}},
  "settings": {"executionOrder": "v1"}
}

# Workflow 3: Daily Analytics Report (cron 9am)
wf3 = {
  "name": "QuickKitAI — Daily Analytics Report",
  "nodes": [
    {"parameters": {"rule": {"interval": [{"field": "hours", "hour": [9]}]}},
     "name": "Daily 9AM", "type": "n8n-nodes-base.scheduleTrigger", "typeVersion": 1.1, "position": [250, 300]},
    {"parameters": {"url": "http://127.0.0.1:8803/api/analytics", "sendHeaders": False, "options": {}},
     "name": "Fetch Analytics", "type": "n8n-nodes-base.httpRequest", "typeVersion": 4.2, "position": [500, 300]},
    {"parameters": {"url": "http://172.17.0.1:9001/exec", "sendBody": True, "specifyBody": "json",
      "jsonBody": "={{ JSON.stringify({ command: 'echo DAILY_REPORT cpu=' + $json.system_metrics.cpu + ' mem=' + $json.system_metrics.memory.percent }) }}", "options": {}},
     "name": "Push Report", "type": "n8n-nodes-base.httpRequest", "typeVersion": 4.2, "position": [750, 300]}
  ],
  "connections": {"Daily 9AM": {"main": [[{"node": "Fetch Analytics", "type": "main", "index": 0}]]},
                  "Fetch Analytics": {"main": [[{"node": "Push Report", "type": "main", "index": 0}]]}},
  "settings": {"executionOrder": "v1"}
}

for i, wf in enumerate([wf1, wf2, wf3], 1):
    res = post("/api/v1/workflows", wf)
    if "id" in res:
        print(f"WF{i} created: {res['id']} ({wf['name']})")
        act = activate(res["id"])
        print(f"  activated: {act.get('active', act.get('error','?'))}")
    else:
        print(f"WF{i} FAILED: {res}")
