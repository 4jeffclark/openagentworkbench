# Hermes state-export (MVP4.6 stub)

**Primitive:** `exportState`  
**Status:** unimplemented stub (MVP4.6)  
**Normative continuity:** Release Spiral R4

Declares the Hermes adapter interface for same-runtime backup, host-migration source package, and retirement export. No package is produced in MVP4.

## Scope

| Intent | In stub? | Notes |
|--------|----------|-------|
| Same-runtime backup | declared | Hermes→Hermes family only |
| Host-migration source | declared | like-runtime hosts only |
| Retirement export | declared | customer-takeaway packaging TBD in R4 |
| Cross-runtime remapping | **out** | re-materialize from forged + bindings |
| OpenClaw import/export | **out** | separate OpenClaw family; no unlike packages |

Upstream `hermes profile export/import` may inform R4 but does **not** satisfy the OAW Migratable Instance State Contract.

## Class map (from forged `instanceState` sketch)

| Class | Example labels (baseline sketch) | Export posture |
|-------|------------------------------|----------------|
| migratable | `workspace_primary_context_files`, `agent_memory_files_like_runtime` | Intended for family package (`SOUL.md`, memories, …) |
| runtimeLocal | `session_transcripts`, gateway/runtime caches | Omit or rebuild on import |
| nonCopyable | `secret_values`, `host_bound_credentials`, … | Never copy — reissue (OpenBao) |

## Operator surface

```text
python hq/hq-tools/runtime-adapters/hermes/bin/materialize.py export-state
```

Exits `3` with a stable stub message until R4 implements the primitive.
