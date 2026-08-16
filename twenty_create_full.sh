#!/bin/bash
echo "=== ROLE TABLE ==="
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "\d core.role" 2>/dev/null | head -20
echo ""
echo "=== INSERT ROLE ==="
ROLEID=$(python3 -c "import uuid; print(uuid.uuid4())")
WID=$(python3 -c "import uuid; print(uuid.uuid4())")
APPID=$(python3 -c "import uuid; print(uuid.uuid4())")

docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "
INSERT INTO core.role (id, name, description, canUpdateAllSettings, canReadAllObjectRecords, canSoftDeleteAllObjectRecords, canDestroyAllObjectRecords)
VALUES ('$ROLEID', 'Admin', 'Admin role with full access', true, true, true, true);" 2>&1
echo "ROLE: $ROLEID"

docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "
INSERT INTO core.workspace (id, \"displayName\", subdomain, \"activationStatus\", \"workspaceCustomApplicationId\", \"defaultRoleId\") 
VALUES ('$WID', 'QuickKitAI', 'quickkitai', 'ACTIVE', '$APPID', '$ROLEID');" 2>&1
echo "WS: $WID"

echo "=== VERIFY ==="
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "SELECT id, \"displayName\" FROM core.workspace;" 2>/dev/null
