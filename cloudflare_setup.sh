#!/bin/bash
# Set up Cloudflare DNS for Twenty CRM
echo "=== GET ZONE ==="
ZONE_ID=$(curl -s "https://api.cloudflare.com/client/v4/zones?name=quickkitai.com" \
  -H "Authorization: Bearer $CLOUDFLARE_TOKEN" \
  -H "Content-Type: application/json" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['result'][0]['id'] if d.get('result') else 'FAIL')")
echo "Zone: $ZONE_ID"

echo "=== CREATE DNS RECORD ==="
curl -s -X POST "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/dns_records" \
  -H "Authorization: Bearer $CLOUDFLARE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"type":"A","name":"crm","content":"200.97.174.111","proxied":true,"ttl":1}' | python3 -c "
import sys,json; d=json.load(sys.stdin)
if d.get('success'): print('DNS Created:', d['result']['name'], '->', d['result']['content'])
else: print('FAIL:', d.get('errors'))
"
