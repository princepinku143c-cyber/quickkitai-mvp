#!/usr/bin/env python3
"""Import n8n workflow + API key into postgres DB via webhook exec."""
import json, uuid, base64, sys

# Read workflow
with open("/opt/data/quickkitai_mvp/n8n_workflows/lead_sync.json") as f:
    wf = json.load(f)

wf_id = str(uuid.uuid4())
user_id = "c52f797d-e0d1-4eee-a8da-6175051e90b1"
api_key = "qkai_" + base64.b64encode(uuid.uuid4().bytes).decode().replace("/","_")[:40]

sql = f"""
INSERT INTO workflow_entity (id, name, active, nodes, connections, settings, "staticData", "pinData", "createdAt", "updatedAt", "versionId")
VALUES (
  '{wf_id}',
  '{wf['name'].replace("'","''")}',
  false,
  '{json.dumps(wf['nodes']).replace("'","''")}',
  '{json.dumps(wf.get('connections',{})).replace("'","''")}',
  '{json.dumps(wf.get('settings',{})).replace("'","''")}',
  '{json.dumps(wf.get('staticData',{})).replace("'","''")}',
  'null',
  NOW(), NOW(),
  '{str(uuid.uuid4())}'
);

INSERT INTO user_api_keys (id, "userId", label, "apiKey", "createdAt", "updatedAt")
VALUES ('{str(uuid.uuid4())}', '{user_id}', 'quickkitai-n8n', '{api_key}', NOW(), NOW());
"""
# Clean minified SQL
sql = '\n'.join(line.strip() for line in sql.split('\n') if line.strip())
sql_b64 = base64.b64encode(sql.encode()).decode()

import urllib.request
cmd = f'docker exec quickkitai_postgres psql -U quickkitai -d quickkitai -c "$(echo {sql_b64} | base64 -d)"'
payload = json.dumps({"command": cmd}).encode()
req = urllib.request.Request("http://172.17.0.1:9001/exec", data=payload, headers={"Content-Type":"application/json"})
resp = json.loads(urllib.request.urlopen(req, timeout=15).read())
print(resp.get("output","ERR"))
print("---")
print("WF_ID:", wf_id)
print("N8N_API_KEY:", api_key)
