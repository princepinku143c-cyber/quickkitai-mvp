#!/bin/bash
echo "=== SIGNUP CORRECTLY ==="
curl -s --max-time 10 -X POST http://localhost:3001/metadata \
  -H "Content-Type: application/json" \
  -d '{"query":"mutation { signUp(email: \"admin@quickkitai.com\", password: \"QuickKitAI_Admin_2026\", displayName: \"QuickKitAI\") { loginToken { token } workspaceUrlsAndId { id } } }"}' | head -c 500
echo ""
echo "---"
echo "=== TRY WITH WORKSPACE ==="
curl -s --max-time 10 -X POST http://localhost:3001/metadata \
  -H "Content-Type: application/json" \
  -d '{"query":"mutation { signUp(email: \"admin@quickkitai.com\", password: \"QuickKitAI_Admin_2026\", workspace: {displayName: \"QuickKitAI\"}) { loginToken { token } workspaceUrlsAndId { id } } }"}' | head -c 500
echo ""
