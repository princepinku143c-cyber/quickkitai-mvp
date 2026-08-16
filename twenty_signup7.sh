#!/bin/bash
echo "=== AVAILABLE WORKSPACES DTO ==="
docker exec quickkitai_twenty sh -c "cat /app/packages/twenty-server/dist/engine/core-modules/auth/dto/available-workspaces.dto.js 2>/dev/null | head -30"
echo ""
echo "=== TRY SIGNUP RIGHT ==="
curl -s --max-time 10 -X POST http://localhost:3001/metadata \
  -H "Content-Type: application/json" \
  -d '{"query":"mutation { signUp(email: \"admin@quickkitai.com\", password: \"QuickKitAI_Admin_2026\") { tokens { accessToken refreshToken } availableWorkspaces { id subdomain } } }"}' | head -c 500
echo ""
