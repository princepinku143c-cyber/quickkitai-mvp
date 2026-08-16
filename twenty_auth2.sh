#!/bin/bash
# Discover auth endpoints
echo "=== ALL AUTH ENDPOINTS ==="
curl -s --max-time 5 -o /dev/null -w "auth/ (GET): %{http_code}" http://localhost:3001/auth/ 2>&1
echo ""
echo "=== GRAPHQL MUTATIONS ==="
curl -s --max-time 10 -X POST http://localhost:3001/graphql \
  -H "Content-Type: application/json" \
  -d '{"query":"mutation { signUp(email: \"a@b.com\", password: \"pass\", firstName: \"A\", lastName: \"B\", workspaceDisplayName: \"C\") { user { id email } tokens { accessToken refreshToken } workspace { id displayName } } }"}' | head -c 300
echo ""
echo "=== TRY V2 ==="
curl -s --max-time 5 http://localhost:3001/rest 2>/dev/null | head -c 200
echo ""
echo "=== REST/OPEN ==="
curl -s --max-time 5 http://localhost:3001/rest/auth 2>/dev/null | head -c 200
echo ""
