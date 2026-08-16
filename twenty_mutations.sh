#!/bin/bash
# Twenty CRM - try GraphQL signup/introspection
echo "=== CHECK AVAILABLE MUTATIONS ==="
curl -s --max-time 10 -X POST http://localhost:3001/graphql \
  -H "Content-Type: application/json" \
  -d '{
    "query": "mutation { createWorkspace(data: {domain: \"quickkitai\", displayName: \"QuickKitAI\", activationStatus: ACTIVE, subscriptionStatus: ACTIVE}) { id displayName } }",
    "variables": {}
  }' | head -c 300
echo ""
echo "=== NO AUTH MUTATION ==="
curl -s --max-time 10 -X POST http://localhost:3001/graphql \
  -H "Content-Type: application/json" \
  -d '{
    "query": "mutation { generateApiKeyToken(workspaceId: \"1\", apiKeyId: \"1\") { token } }"
  }' | head -c 300
echo ""
echo "=== FRONTEND PAGE ==="
curl -s --max-time 5 http://localhost:3001/auth/sign-up 2>/dev/null | head -c 300
echo ""
