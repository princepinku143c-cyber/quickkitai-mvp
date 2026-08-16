#!/bin/bash
# Run Twenty worker for migrations
echo "=== RUN WORKER ==="
docker exec quickkitai_twenty sh -c "cd /app/packages/twenty-server && node dist/command/command database:migrate 2>&1 | tail -10"
echo ""
echo "=== CHECK COMMANDS ==="
docker exec quickkitai_twenty sh -c "cd /app/packages/twenty-server && ls dist/command/ 2>/dev/null | head -10" 2>/dev/null
echo ""
echo "=== TRY DIRECT MIGRATE ==="
docker exec quickkitai_twenty sh -c "cd /app/packages/twenty-server && node -e \"require('./dist/database/commands/migrate.js')\" 2>&1 | tail -5" 2>/dev/null
echo ""
