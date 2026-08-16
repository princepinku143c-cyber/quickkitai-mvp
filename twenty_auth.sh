#!/bin/bash
# Twenty CRM - try signup via auth endpoint
echo "=== SIGN-UP VIA AUTH ==="
curl -s --max-time 10 -X POST http://localhost:3001/auth/sign-up \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@quickkitai.com",
    "password": "QuickKitAI_Admin_2026",
    "firstName": "Prince",
    "lastName": "Pinku",
    "workspaceDisplayName": "QuickKitAI",
    "captchaToken": "NO_CAPTCHA"
  }' 2>/dev/null | head -c 500
echo ""
echo "=== TRY WITHOUT CAPTCHA ==="
curl -s --max-time 10 -X POST http://localhost:3001/auth/sign-up \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@quickkitai.com",
    "password": "QuickKitAI_Admin_2026",
    "firstName": "Prince",
    "lastName": "Pinku",
    "workspaceDisplayName": "QuickKitAI"
  }' 2>/dev/null | head -c 500
echo ""
