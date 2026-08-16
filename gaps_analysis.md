# GAPS ANALYSIS - What's MISSING beyond the 27 doc points + 27 dashboard features

## A. BEYOND THE DOC (things doc didn't cover but enterprise needs):
1. **Rate Limiting / Throttling** - doc me nahi, but agents can spam APIs. Need per-agent rate limiter.
2. **Model/Provider Abstraction + Fallback** - if one LLM down, switch. Doc silent.
3. **A/B Testing / Canary Deploy** - deploy to 5% agents first, watch, then 100%.
4. **Drift Detection** - model behavior changes over time, need alert (doc 22 partial).
5. **Adversarial Red-Team Scheduler** - doc 24 says red-team but no automated schedule.
6. **Data Residency / Geo-fencing** - EU data stays EU. Doc 7/20 vague.
7. **Consent Management UI** - GDPR explicit consent capture per use.
8. **SOC2 / ISO Audit Export** - doc 22 audit but no export format for certifiers.
9. **Agent Identity / Non-Human Identity (NHI) Management** - treat agents as identities.
10. **Supply Chain / Dependency Scanning** - agent code deps vulnerable? Doc silent.
11. **Explainability Dashboard** - WHY agent did X, plain language for client.
12. **Feedback Loop / RLHF opt-in** - improve agents from corrections.
13. **Multi-tenant Billing** - per-client invoice from cost monitor.
14. **Disaster Recovery (DR) Runbook** - not just backup, full DR site.
15. **Kill Switch Propagation** - one kill stops ALL child agents (cascade).

## B. THINGS IN DOC BUT NOT IN 27-FEATURE LIST (sub-items missed):
- Doc 10: "auto-renew review" - need auto-renew toggle UI
- Doc 13: "risky compliance topics pe expert review" - expert review routing
- Doc 19: "client notify if relevant" - client-facing incident notification
- Doc 20: "timezone / retention period" - timezone-aware scheduling + retention enforcement
- Doc 24: "monthly audit compulsory" - enforce (block if skipped)
- Doc 25 short: "logs on" - log immutability guarantee

## C. CROSS-CUTTING (process, not just feature):
- Staff training on the 27 rules
- Client education (they must use approval queue)
- Vendor risk assessment for n8n/Twenty/Cloudflare
- Insurance / liability coverage for AI errors
- Legal jurisdiction mapping (which law applies per client)

## SUMMARY
27 doc points = covered by 27 features.
GAPS = 15 additional enterprise features (A) + 6 doc sub-items (B) + 5 process items (C).
TOTAL remaining beyond current scope: ~26 more items.
