"""Get full opencode-zen credential details."""
import json

path = "/opt/data/profiles/swarm/auth.json"
with open(path) as f:
    auth = json.load(f)

cp = auth.get("credential_pool", {})

if "opencode-zen" in cp:
    for k in cp["opencode-zen"]:
        print(f"ID:                {k.get('id')}")
        print(f"Label:             {k.get('label')}")
        print(f"Auth type:         {k.get('auth_type')}")
        print(f"Priority:          {k.get('priority')}")
        print(f"Source:            {k.get('source')}")
        print(f"Last status:       {k.get('last_status')}")
        print(f"Fingerprint:       {k.get('secret_fingerprint')}")
        print(f"Base URL:          {k.get('base_url')}")
        # Check if secret_fingerprint contains actual key data
        fp = k.get('secret_fingerprint', '')
        print(f"Has fingerprint:   {bool(fp)}")
        if fp and not fp.startswith('sha256:'):
            print(f"  -> could be raw key (length={len(fp)})")
        else:
            print(f"  -> hashed/redacted")

# Also check if there are env vars set
import os
print(f"\nEnv OPENCODE_ZEN_API_KEY: {'SET' if os.environ.get('OPENCODE_ZEN_API_KEY') else 'NOT SET'}")
print(f"Env OPENCODE_GO_API_KEY: {'SET' if os.environ.get('OPENCODE_GO_API_KEY') else 'NOT SET'}")
