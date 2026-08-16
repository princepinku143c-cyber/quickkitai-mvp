#!/bin/bash
echo "=== RAW WORKSPACES ==="
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "SELECT id, \"displayName\", subdomain, \"activationStatus\" FROM core.workspace;" 2>/dev/null
echo ""
echo "=== RAW USERS ==="
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "SELECT id, email FROM core.user;" 2>/dev/null
echo ""
echo "=== ENUM VALUES ==="
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "SELECT enum_range(null::core.\"workspace_activationStatus_enum\");" 2>/dev/null
echo ""
