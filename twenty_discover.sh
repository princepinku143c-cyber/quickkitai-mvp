#!/bin/bash
# Twenty CRM - discover API
echo "=== AUTH ENDPOINTS ==="
curl -s --max-time 5 -o /dev/null -w "auth: %{http_code}" http://localhost:3001/auth
echo ""
curl -s --max-time 5 -o /dev/null -w "auth/sign-in: %{http_code}" http://localhost:3001/auth/sign-in
echo ""
curl -s --max-time 5 -o /dev/null -w "rest/auth: %{http_code}" http://localhost:3001/rest/auth/sign-up
echo ""
echo "=== REST AVAILABLE ==="
curl -s --max-time 5 http://localhost:3001/rest 2>/dev/null | head -c 200
echo ""
echo "=== PAGE TITLE ==="
curl -s --max-time 5 http://localhost:3001/ 2>/dev/null | grep -o '<title>[^<]*</title>' | head -1
echo ""
