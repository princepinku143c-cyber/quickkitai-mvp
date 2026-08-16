#!/bin/bash
# Twenty CRM - Sign up admin workspace
echo "=== SIGN UP ==="
RESULT=$(curl -s --max-time 10 -X POST http://localhost:3001/auth/sign-up \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@quickkitai.com",
    "password": "QuickKitAI_Admin_2026",
    "firstName": "Prince",
    "lastName": "Pinku",
    "workspaceDisplayName": "QuickKitAI"
  }' 2>/dev/null)
echo "$RESULT" | head -c 500
echo ""
echo "---"
echo "=== TRY SIGN-IN ==="
curl -s --max-time 10 -X POST http://localhost:3001/auth/sign-in \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@quickkitai.com",
    "password": "QuickKitAI_Admin_2026"
  }' 2>/dev/null | head -c 500
echo ""
