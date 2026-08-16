#!/bin/bash
WID=$(python3 -c "import uuid; print(uuid.uuid4())")
MYUID=$(python3 -c "import uuid; print(uuid.uuid4())")

docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "
INSERT INTO core.workspace (id, \"displayName\", \"domainName\", \"activationStatus\", \"subscriptionStatus\") 
VALUES ('$WID', 'QuickKitAI', 'quickkitai', 'ACTIVE', 'ACTIVE');" 2>/dev/null

docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "
INSERT INTO core.user (id, email, \"firstName\", \"lastName\") 
VALUES ('$MYUID', 'admin@quickkitai.com', 'Prince', 'Pinku');" 2>/dev/null

docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "
INSERT INTO core.\"userWorkspace\" (\"userId\", \"workspaceId\") 
VALUES ('$MYUID', '$WID');" 2>/dev/null

echo "Workspace: $WID"
echo "User: $MYUID"
echo "=== VERIFY ==="
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "SELECT w.id, w.\"displayName\", u.email FROM core.workspace w JOIN core.\"userWorkspace\" uw ON uw.\"workspaceId\"=w.id JOIN core.user u ON u.id=uw.\"userId\";" 2>/dev/null
