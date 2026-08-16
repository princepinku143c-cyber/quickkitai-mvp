#!/bin/bash
WID=$(python3 -c "import uuid; print(uuid.uuid4())")
APPID=$(python3 -c "import uuid; print(uuid.uuid4())")
echo "WID=$WID APPID=$APPID"
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "
INSERT INTO core.workspace (id, \"displayName\", subdomain, \"activationStatus\", \"workspaceCustomApplicationId\") 
VALUES ('$WID', 'QuickKitAI', 'quickkitai', 'ACTIVE', '$APPID');" 2>&1
