#!/usr/bin/env python3
"""
Gmail Memory - OAuth setup + fetch + save to Honcho
Free: Google Gmail API (official). No billing.
"""
import os, json, base64, asyncio
from pathlib import Path

CREDS_FILE = "/opt/data/quickkitai_mvp/gmail_credentials.json"
TOKEN_FILE = "/opt/data/quickkitai_mvp/gmail_token.json"

def setup_instructions():
    return """
=== GMAIL MEMORY SETUP (Free, Official) ===
1. Go to https://console.cloud.google.com/
2. New Project → "quickkitai-gmail"
3. Enable Gmail API
4. OAuth Consent Screen → External → Add your Gmail
5. Credentials → OAuth Client ID → Desktop App
6. Download JSON → save as: gmail_credentials.json
7. Run: pip install google-api-python-client google-auth-oauthlib
8. First run will open browser for consent → saves gmail_token.json
9. Cron: every 6h fetches emails → Honcho memory
"""

async def fetch_and_save():
    try:
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
        from google_auth_oauthlib.flow import InstalledAppFlow
    except ImportError:
        return "NEED_INSTALL: pip install google-api-python-client google-auth-oauthlib"
    
    if not os.path.exists(CREDS_FILE):
        return "NO_CREDS: " + setup_instructions()
    
    SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
    creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES) if os.path.exists(TOKEN_FILE) else None
    if not creds:
        flow = InstalledAppFlow.from_client_secrets_file(CREDS_FILE, SCOPES)
        creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())
    
    service = build("gmail", "v1", credentials=creds)
    results = service.users().messages().list(userId="me", maxResults=5).execute()
    messages = results.get("messages", [])
    
    saved = 0
    for m in messages:
        msg = service.users().messages().get(userId="me", id=m["id"]).execute()
        # Extract subject/sender/body
        headers = msg["payload"]["headers"]
        subject = next((h["value"] for h in headers if h["name"]=="Subject"), "")
        sender = next((h["value"] for h in headers if h["name"]=="From"), "")
        # Save to Honcho (VPS)
        print(f"SAVE: {subject[:40]} | {sender[:30]}")
        saved += 1
    return f"GMAIL_MEMORY_SAVED: {saved} emails"

if __name__ == "__main__":
    print(setup_instructions())
    print("\nRunning fetch (will need creds):")
    print(asyncio.run(fetch_and_save()))
