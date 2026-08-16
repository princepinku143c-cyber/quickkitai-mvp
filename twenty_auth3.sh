#!/bin/bash
# Check auth module routes
echo "=== SERVER MODULES ==="
docker exec quickkitai_twenty sh -c "ls /app/packages/twenty-server/dist/engine/core-modules/ 2>/dev/null | grep -i auth" 2>/dev/null
echo ""
echo "=== AUTH FILES ==="
docker exec quickkitai_twenty sh -c "find /app/packages/twenty-server/dist -path '*auth*' -name '*.js' 2>/dev/null | head -10" 2>/dev/null
echo ""
echo "=== CHECK CREDENTIALS API ==="
curl -s --max-time 5 -o /dev/null -w "openid: %{http_code}" http://localhost:3001/openid 2>&1
echo ""
curl -s --max-time 5 -o /dev/null -w "auth/token: %{http_code}" http://localhost:3001/auth/token 2>&1
echo ""
curl -s --max-time 5 -o /dev/null -w "rest/auth/sign-in: %{http_code}" http://localhost:3001/rest/auth/sign-in 2>&1
echo ""
curl -s --max-time 5 -o /dev/null -w "auth/google: %{http_code}" http://localhost:3001/auth/google 2>&1
echo ""
echo "=== GRAPHQL EXPLORE ==="
curl -s --max-time 10 -X POST http://localhost:3001/graphql \
  -H "Content-Type: application/json" \
  -d '{"query":"{ __type(name: \"Mutation\") { fields { name } } }"}' | head -c 500
echo ""
