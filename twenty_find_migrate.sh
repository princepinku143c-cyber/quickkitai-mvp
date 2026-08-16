#!/bin/bash
# Find migration tools
echo "=== CHECK PACKAGE.JSON ==="
docker exec quickkitai_twenty sh -c "cat /app/package.json 2>/dev/null | grep -A 20 '\"scripts\"' | head -25" 2>/dev/null
echo ""
echo "=== CHECK YARN ==="
docker exec quickkitai_twenty sh -c "which yarn npm node 2>/dev/null" 2>/dev/null
echo ""
echo "=== CHECK NODE ==="
docker exec quickkitai_twenty node --version 2>/dev/null
echo ""
echo "=== YARN COMMANDS ==="
docker exec quickkitai_twenty sh -c "cat /app/package.json 2>/dev/null | grep -E '\"migrate|\":' | head -10" 2>/dev/null
echo ""
echo "=== TRY WORKER MIGRATION ==="
docker exec quickkitai_twenty sh -c "cd /app && node packages/twenty-server/dist/src/database/commands/data-source.js 2>&1 | head -5" 2>/dev/null
echo ""
