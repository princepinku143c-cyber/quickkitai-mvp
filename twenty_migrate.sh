#!/bin/bash
# Run Twenty database migrations
echo "=== MIGRATION STATUS ==="
docker exec quickkitai_twenty sh -c "cd /app && npx ts-node --transpile-only packages/twenty-server/src/database/commands/migrate.ts 2>&1 | tail -20" 2>/dev/null
echo ""
echo "=== CHECK TABLES AFTER ==="
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "SELECT table_name FROM information_schema.tables WHERE table_schema='core' LIMIT 10;" 2>/dev/null
echo ""
