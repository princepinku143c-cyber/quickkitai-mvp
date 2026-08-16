#!/bin/bash
# Check signUp DTO parameters
echo "=== SIGNUP DTO ==="
docker exec quickkitai_twenty sh -c "ls /app/packages/twenty-server/dist/engine/core-modules/auth/dto/ 2>/dev/null" 2>/dev/null
echo ""
echo "=== VERIFY-EMAIL DTO ==="
docker exec quickkitai_twenty sh -c "cat /app/packages/twenty-server/dist/engine/core-modules/auth/dto/verify-email-and-get-login-token.dto.js 2>/dev/null | head -20" 2>/dev/null
echo ""
echo "==== TRY DIRECT SIGNUP GRAPHQL ==="
curl -s --max-time 10 -X POST http://localhost:3001/graphql \
  -H "Content-Type: application/json" \
  -d '{"query":"mutation signUp($email: String!, $password: String!, $firstName: String!, $lastName: String!, $workspaceDisplayName: String!) { signUp(email: $email, password: $password, firstName: $firstName, lastName: $lastName, workspaceDisplayName: $workspaceDisplayName) { user { id email } tokens { accessToken refreshToken } workspace { id displayName } } }","variables":{"email":"admin@quickkitai.com","password":"QuickKitAI_Admin_2026","firstName":"Prince","lastName":"Pinku","workspaceDisplayName":"QuickKitAI"}}' | head -c 500
echo ""
