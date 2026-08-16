#!/bin/bash
# Check auth resolver mutations
docker exec quickkitai_twenty sh -c "grep -o '@Mutation\|@Query\|signUp\|renewToken\|impersonate\|signIn\|verify' /app/packages/twenty-server/dist/engine/core-modules/auth/auth.resolver.js 2>/dev/null | head -20"
echo ""
echo "=== CHECK RESOLVER STRUCTURE ==="
docker exec quickkitai_twenty sh -c "cat /app/packages/twenty-server/dist/engine/core-modules/auth/auth.resolver.js 2>/dev/null | head -80" | grep -E "Mutation|signUp|signIn|renew|verify|email|password" | head -20
