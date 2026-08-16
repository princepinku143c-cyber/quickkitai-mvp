# QuickKitAI - CREDENTIAL INVENTORY (Double-Check Doc)
# Generated: 2026-07-27 | Owner: Prince Pinku
# Values are MASKED. Real values in: /opt/data/quickkitai_mvp/data/security/api_keys.json

## STORED CREDENTIALS (confirmed present):
- [YES] Cloudflare API Token: cfut_I...e523 (file: data/security/api_keys.json)
- [YES] Cloudflare Account ID: 089f6b...90bf (file: data/security/api_keys.json)

## NOT FOUND (never stored / need to re-add):
- [NO] GitHub Token (ghp_/github_pat) - not in any .env, api_keys.json, or host scan
- [NO] Vercel Token (dop_v/YZA) - not found anywhere on host

## WHERE CHECKED:
- /opt/data/quickkitai_mvp/.env (clean)
- /opt/data/profiles/swarm/.env (clean)
- /opt/data/profiles/swarm/config.yaml (no cloudflare/github/vercel)
- docker-compose.yml (clean)
- data/security/api_keys.json (only cloudflare)
- Hermes container env vars (none of these)
- Full host grep for ghp_/github_pat/vercel/dop_v (only cloudflared.deb matched)

## CONCLUSION:
User said "sab kuch dia tha with API key" but system only has Cloudflare.
GitHub + Vercel tokens are MISSING from storage. Either:
(a) they were given in chat but never persisted to a file, or
(b) conversation reset cleared them before save.
ACTION: User must re-provide GitHub + Vercel tokens to store securely.

## STRICT MEMORY RULE (added 2026-07-27):
- Any credential user provides MUST be saved to data/security/api_keys.json immediately
- Never rely on chat memory alone for secrets
- On session start, load this inventory + confirm with user
- If a credential is referenced but missing → ASK user, don't guess

