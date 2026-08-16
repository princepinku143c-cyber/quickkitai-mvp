#!/bin/bash
echo "=== CREATE WORKSPACE DIRECTLY ==="
# Generate UUIDs
WID=$(python3 -c "import uuid; print(uuid.uuid4())")
UID=$(python3 -c "import uuid; print(uuid.uuid4())")
echo "Workspace: $WID"
echo "User: $UID"

# Insert workspace
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "
INSERT INTO core.workspace (id, \"displayName\", \"domainName\", \"activationStatus\", \"subscriptionStatus\") 
VALUES ('$WID', 'QuickKitAI', 'quickkitai', 'ACTIVE', 'ACTIVE');" 2>/dev/null

# Insert admin user 
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "
INSERT INTO core.user (id, email, \"firstName\", \"lastName\") 
VALUES ('$UID', 'admin@quickkitai.com', 'Prince', 'Pinku');" 2>/dev/null

# Link user to workspace
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "
INSERT INTO core.\"userWorkspace\" (\"userId\", \"workspaceId\") 
VALUES ('$UID', '$WID');" 2>/dev/null

echo "=== CHECK ==="
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "SELECT w.id, w.\"displayName\", u.email FROM core.workspace w JOIN core.\"userWorkspace\" uw ON uw.\"workspaceId\"=w.id JOIN core.user u ON u.id=uw.\"userId\";" 2>/dev/null
echo ""
