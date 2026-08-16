#!/bin/bash
W_ID=$(python3 -c "import uuid; print(uuid.uuid4())")
U_ID=$(python3 -c "import uuid; print(uuid.uuid4())")

# Insert workspace with correct columns
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "
INSERT INTO core.workspace (id, \"displayName\", subdomain, \"activationStatus\", \"workspaceCustomApplicationId\") 
VALUES ('$W_ID', 'QuickKitAI', 'quickkitai', 'ACTIVE', uuid_generate_v4());" 2>/dev/null

# Insert user
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "
INSERT INTO core.user (id, email, \"firstName\", \"lastName\") 
VALUES ('$U_ID', 'admin@quickkitai.com', 'Prince', 'Pinku');" 2>/dev/null

# Link user to workspace
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "
INSERT INTO core.\"userWorkspace\" (\"userId\", \"workspaceId\") 
VALUES ('$U_ID', '$W_ID');" 2>/dev/null

echo "=== VERIFY ==="
docker exec quickkitai_twenty_db psql -U twenty -d twenty -c "SELECT w.id, w.\"displayName\", u.email FROM core.workspace w JOIN core.\"userWorkspace\" uw ON uw.\"workspaceId\"=w.id JOIN core.user u ON u.id=uw.\"userId\";" 2>/dev/null
