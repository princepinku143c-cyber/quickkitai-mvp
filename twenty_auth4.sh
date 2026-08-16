#!/bin/bash
# Check auth module exports
echo "=== AUTH MODULE ==="
docker exec quickkitai_twenty sh -c "ls /app/packages/twenty-server/dist/engine/core-modules/auth/ 2>/dev/null" | head -20
echo ""
echo "=== AUTH CONTROLLER ==="
docker exec quickkitai_twenty sh -c "grep -l 'signUp\|signUp\|SignUp\|signIn' /app/packages/twenty-server/dist/engine/core-modules/auth/*.js 2>/dev/null" | head -5
echo ""
echo "=== AUTH RESOLVER ==="
docker exec quickkitai_twenty sh -c "ls /app/packages/twenty-server/dist/engine/core-modules/auth/resolvers/ 2>/dev/null" | head -10
echo ""
echo "=== TRY AUTH/TOKEN ==="
curl -s --max-time 10 -X POST http://localhost:3001/auth/token \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@quickkitai.com","password":"QuickKitAI_Admin_2026"}' | head -c 300
echo ""
