#!/bin/bash
echo "=== WORKSPACE CONSTRAINTS ==="
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "\d core.workspace" 2>/dev/null | grep -E "UNIQUE|PRIMARY"
echo ""
echo "=== TRY INSERT WITH FULL DETAILS ==="
WID=$(python3 -c "import uuid; print(uuid.uuid4())")
docker exec -e WID=$WID quickkitai_twenty_db psql -U twenty -d twenty -c "INSERT INTO core.workspace (id, \"displayName\", subdomain, \"activationStatus\") VALUES ('$WID', 'QuickKitAI', 'quickkitai', 'ACTIVE');" 2>&1
echo ""
echo "=== CHECK AGAIN ==="
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "SELECT COUNT(*) FROM core.workspace;" 2>/dev/null
echo ""
