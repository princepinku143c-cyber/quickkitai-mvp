"""Check auth.json credential pool for opencode-zen keys."""
import json

path = "/opt/data/profiles/swarm/auth.json"
with open(path) as f:
    auth = json.load(f)

cp = auth.get("credential_pool", {})
print("Credential pool providers:", list(cp.keys()))

for provider, keys in cp.items():
    print(f"\n{provider}: {len(keys)} key(s)")
    for k in keys:
        print(f"  - id={k.get('id')} label={k.get('label')} status={k.get('last_status')}")

# Also check if opencode-zen is in there
if "opencode-zen" in cp:
    print("\n✅ opencode-zen keys found in credential pool")
else:
    print("\n❌ No opencode-zen keys in credential pool")
    print("   Only available: copilot, nous")
