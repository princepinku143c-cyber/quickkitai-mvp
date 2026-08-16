#!/bin/bash
echo "=== SIGN-UP INPUT ==="
docker exec quickkitai_twenty sh -c "cat /app/packages/twenty-server/dist/engine/core-modules/auth/dto/sign-up.input.js 2>/dev/null | head -30"
echo ""
echo "=== SIGN-UP-IN-NEW-WORKSPACE ==="
docker exec quickkitai_twenty sh -c "cat /app/packages/twenty-server/dist/engine/core-modules/auth/dto/sign-up-in-new-workspace.input.js 2>/dev/null | head -40"
echo ""
echo "=== SIGN-UP DTO ==="
docker exec quickkitai_twenty sh -c "cat /app/packages/twenty-server/dist/engine/core-modules/auth/dto/sign-up.dto.js 2>/dev/null | head -30"
echo ""
echo "=== TRY METADATA GRAPHQL ==="
curl -s --max-time 10 -X POST http://localhost:3001/metadata \
  -H "Content-Type: application/json" \
  -d '{"query":"mutation signUp($email: String!, $password: String!, $firstName: String!, $lastName: String!, $workspaceDisplayName: String!) { signUp(email: $email, password: $password, firstName: $firstName, lastName: $lastName, workspaceDisplayName: $workspaceDisplayName) { user { id } } }","variables":{"email":"admin@quickkitai.com","password":"QuickKitAI_Admin_2026","firstName":"Prince","lastName":"Pinku","workspaceDisplayName":"QuickKitAI"}}' | head -c 300
echo ""
