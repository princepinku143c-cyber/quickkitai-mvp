# QuickKitAI durable memory contract

The local memory stack has three compatible backends:

- `agents.agent_memory.AgentMemory`: durable JSON key/value memory with atomic replacement and an OS file lock.
- `agents.advanced_memory.AdvancedMemory`: episodic, semantic, and long-term JSON tiers.
- `memory_store.MemoryStore`: canonical SQLite store used by the API; Redis/Chroma are optional cache/index layers only.

## Isolation

Legacy callers use the `global` namespace. Client-aware callers must pass either
`namespace="tenant:client"` or `tenant_id=...`, `client_id=...`. Reads, searches,
TTL cleanup, and deletes are filtered to that namespace. Namespace names are
restricted to `[A-Za-z0-9_.:-]` and are not filesystem paths.

## Durability and retention

Writes use atomic JSON replacement or SQLite transactions. `health()` reports
only a local persistence probe; it does not claim GBrain or Honcho availability.
Use `purge_expired()` for TTL cleanup and `retention(max_age_days=...)` on
`AdvancedMemory` for explicit maintenance. `delete_namespace()` is scoped: the
JSON backend only deletes its current namespace, the advanced global namespace
is protected, and SQLite deletes require the current namespace.

## External memory directories

GBrain and Honcho are optional integrations. Their directory presence is not a
live-health signal. A live claim requires an actual health/write/read/restart
probe against the configured service; absent such a probe, report them as
unverified.
