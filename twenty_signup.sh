#!/bin/bash
# Twenty CRM - sign up
echo "=== TRY SIGN UP ==="
SIGNUP=$(curl -s --max-time 10 -X POST http://localhost:3001/rest/auth/sign-up \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@quickkitai.com",
    "password": "QuickKitAI_Admin_2026",
    "firstName": "Prince",
    "lastName": "Pinku",
    "workspaceName": "QuickKitAI"
  }' 2>/dev/null)
echo "$SIGNUP" | head -c 500
echo ""
echo "---"
echo "=== AUTH/SIGN-IN (try GET) ==="
curl -s --max-time 5 http://localhost:3001/auth/sign-in -o /dev/null -w "%{http_code}"
echo ""
echo "=== AUTH TOKEN ==="
curl -s --max-time 10 -X POST http://localhost:3001/auth/token \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@quickkitai.com",
    "password": "QuickKitAI_Admin_2026"
  }' 2>/dev/null | head -c 300
echo ""
