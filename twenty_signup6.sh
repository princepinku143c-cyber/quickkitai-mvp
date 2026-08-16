#!/bin/bash
echo "=== CHECK RETURN TYPE ==="
docker exec quickkitai_twenty sh -c "cat /app/packages/twenty-server/dist/engine/core-modules/auth/dto/available-workspaces-and-access-tokens.dto.js 2>/dev/null | head -30"
echo ""
echo "=== JUST SIGNUP BASIC ==="
curl -s --max-time 10 -X POST http://localhost:3001/metadata \
  -H "Content-Type: application/json" \
  -d '{"query":"mutation { signUp(email: \"admin@quickkitai.com\", password: \"QuickKitAI_Admin_2026\") { availableWorkspaces { id displayName } } }"}' | head -c 500
echo ""
