#!/bin/bash
WID=$(python3 -c "import uuid; print(uuid.uuid4())")
APPID=$(python3 -c "import uuid; print(uuid.uuid4())")
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "
INSERT INTO core.workspace (id, \"displayName\", subdomain, \"activationStatus\", \"workspaceCustomApplicationId\") 
VALUES ('$WID', 'QuickKitAI', 'quickkitai', 'ACTIVE', '$APPID');" 2>/dev/null && echo "WORKSPACE CREATED: $WID" || echo "FAILED"
echo ""
echo "=== VERIFY ==="
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "SELECT id, \"displayName\", \"activationStatus\" FROM core.workspace;" 2>/dev/null
echo ""
