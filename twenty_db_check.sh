#!/bin/bash
# Twenty CRM - create workspace via database
echo "=== CHECK TWENTY DB ==="
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "\dt" 2>/dev/null | head -20
echo ""
echo "=== CHECK USERS ==="
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "SELECT id, email FROM core.user LIMIT 5;" 2>/dev/null
echo ""
echo "=== CHECK WORKSPACE ==="
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "SELECT id, \"displayName\", \"domainName\" FROM core.workspace LIMIT 5;" 2>/dev/null
echo ""
