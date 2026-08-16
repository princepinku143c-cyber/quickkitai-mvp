#!/bin/bash
echo "=== USER TABLE COLS ==="
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "\d core.user" 2>/dev/null | head -30
echo ""
echo "=== WORKSPACE TABLE ==="
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "\d core.workspace" 2>/dev/null | head -30
echo ""
echo "=== USER WORKSPACE ==="
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "\d core.\"userWorkspace\"" 2>/dev/null | head -20
echo ""
echo "=== RAW COUNTS ==="
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "SELECT count(*) FROM core.user;" 2>/dev/null
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "SELECT count(*) FROM core.workspace;" 2>/dev/null
echo ""
