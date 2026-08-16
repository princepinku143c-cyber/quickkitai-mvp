# DEEP TEST + OPTIMIZATION PLAN (bariki, 20-30 min)
# Goal: har feature try-off karo, glitches nikalo, fix karo, backup lo.

## ROUND 1: P1 TRY-OFF (10 min)
- [ ] Audit: 5 different agents ke actions log karo, verify immutable (edit nahi ho sakta)
- [ ] Approval Gate: youtube(dbl) + demo(single) dono test; wrong approval level block
- [ ] Kill+Rotate: youtube kill karo, creds_rotated check, restart karke dekho recover
- [ ] Edge: agent jo exists nahi uspe action -> 404 handle
- [ ] Glitch check: audit page 50+ logs par slow? pagination?

## ROUND 2: P2 TRY-OFF (10 min)
- [ ] Cost: budget 0 set -> halt immediate? negative amount? reset works?
- [ ] Scope: empty allowed list -> sab block? huge task string? unicode?
- [ ] Content: 20 bad samples (hate/fraud/pii/mixed) + 10 clean -> accuracy
- [ ] Edge: very long text (10k chars) scan crash? timeout?
- [ ] UI: Agents panel mein cost percent live update? scope/scan result clear?

## ROUND 3: P3 TRY-OFF + INTEGRATION (10 min)
- [ ] Policy: set karo approval_required=false -> publish bina approval chalta? (negative test)
- [ ] Policy: cost_halt_pct 50 set -> 50% pe halt?
- [ ] client_scope: new agent banao client_scope=client1 -> isolate?
- [ ] Monthly audit: 100 logs -> report time? telegram format?
- [ ] Safety page: 27 cards responsive? mobile?

## ROUND 4: CROSS-FEATURE GLITCH HUNT
- [ ] Cost halt + Kill+Rotate dono trigger -> conflict?
- [ ] Approval gate + Policy gate dono -> double block log duplicate?
- [ ] Browser: 3 pages (Audit/Agents/Safety) reload glitch?
- [ ] Console errors on all 13 pages?

## OPTIMIZATION (after test)
- Audit log rotate by size (1MB/file)
- Content scan ML model swap (keyword -> lightweight model)
- Cost tracker async save (no lock bottleneck)
- Policy cache (avoid reload every call)

## BACKUP (end)
- Full backup: dashboard_full.py, agent_manager.py, agents/*, repo_golden/src
- Git commit + push
- Verify restore possible

## GLITCH FIX LOG
| # | Feature | Glitch | Fix | Status |
|---|---|---|---|---|
| (fill during run) |
