#!/bin/bash
# Twenty CRM - create workspace + admin account
echo "=== REST ENDPOINTS ==="
curl -s --max-time 5 -o /dev/null -w "healthz: %{http_code}" http://localhost:3001/healthz
echo ""
echo "--- OPEN SIGN-UP ---"
# Try creating a workspace with sign-up mutation
curl -s --max-time 10 -X POST http://localhost:3001/graphql \
  -H "Content-Type: application/json" \
  -d '{
    "query": "mutation SignUp($email: String!, $password: String!, $firstName: String!, $lastName: String!, $workspaceName: String!) { signUp(email: $email, password: $password, firstName: $firstName, lastName: $lastName, workspaceName: $workspaceName) { user { id email } tokens { accessToken refreshToken } workspace { id } } }",
    "variables": {
      "email": "admin@quickkitai.com",
      "password": "QuickKitAI_Admin_2026",
      "firstName": "Prince",
      "lastName": "Pinku",
      "workspaceName": "QuickKitAI"
    }
  }' | head -c 500
echo ""
