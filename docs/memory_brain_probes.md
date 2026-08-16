# Verified GBrain and Honcho probes

`agents/brain_integrations.py` provides the optional external-memory integration without overstating availability.

## Truth rule

GBrain or Honcho is marked `live: true` only after all three operations succeed against the configured URL:

1. `GET <URL>/health`
2. `POST <URL>/memory` with a unique probe key, namespace, and value
3. `GET <URL>/memory/<probe-key>?namespace=<namespace>` returning the exact probe value

If the URL is absent, health fails, write fails, or read does not exactly match, the backend remains unavailable. No package import, config file, or URL alone is treated as proof.

## Configuration

Set URLs in the process environment; do not put tokens in source files:

```text
QUICKKITAI_GBRAIN_URL=http://127.0.0.1:8787
QUICKKITAI_HONCHO_URL=http://127.0.0.1:8000
QUICKKITAI_GBRAIN_TOKEN=<runtime secret>
QUICKKITAI_HONCHO_TOKEN=<runtime secret>
```

Deployment-specific paths can be overridden with `QUICKKITAI_<GBRAIN|HONCHO>_<HEALTH|WRITE|READ|RESTART>_PATH`. Restart is never attempted unless a `*_RESTART_PATH` is explicitly set. Probe output reports `not_configured` otherwise.

## Fallback and isolation

`VerifiedMemory` always writes to the local `AgentMemory` JSON store first. It selects an external backend only after the full probe passes, and local reads remain the durable fallback. `probe_local_restart_and_isolation()` verifies a new process instance can read persisted data and that a second namespace cannot read it.

`probe_isolation()` writes unique values in two external namespaces, then attempts a cross-namespace read. It passes only when both normal probes pass and the second namespace cannot read the first namespace's value.

## Running probes

```bash
python3 -m pytest -q tests/test_brain_integrations.py tests/test_memory_persistence.py
```

The tests use an in-process fake transport and do not contact GBrain, Honcho, or read credentials. A real deployment should run the same probe functions with the configured URLs before reporting an external backend as live.
