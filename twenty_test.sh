#!/bin/bash
# Twenty CRM health check + GraphQL test
echo "=== TWENTY HEALTH ==="
curl -s -o /dev/null -w "%{http_code}" --max-time 5 http://localhost:3001/
echo ""

echo "=== GRAPHQL TEST ==="
curl -s --max-time 10 -X POST http://localhost:3001/graphql \
  -H "Content-Type: application/json" \
  -d '{"query":"query { __schema { queryType { name } } }"}' | head -c 300
echo ""
