# OpenClaw state-export (MVP3.4 stub)

**Primitive:** `exportState`  
**Status:** unimplemented stub (MVP3.4)  
**Normative continuity:** Release Spiral R4

Declares the OpenClaw adapter interface for same-runtime backup, host-migration source package, and retirement export. No package is produced in MVP3.

## Scope

| Intent | In stub? | Notes |
|--------|----------|-------|
| Same-runtime backup | declared | OpenClaw→OpenClaw family only |
| Host-migration source | declared | like-runtime hosts only |
| Retirement export | declared | customer-takeaway packaging TBD in R4 |
| Cross-runtime remapping | **out** | re-materialize from forged + bindings instead |
| Hermes / unlike import | **out** | Hermes stubs are MVP4.6; live unlike move never via this path |

## Class map (from forged `instanceState` sketch)

Labels come from the MVP3.1 sketch on `forge/ops/agents-forged/baseline/forged-agent.json` and Product Documentation — Migratable Instance State. Package schema is TBD until R4.

| Class | Example labels (baseline sketch) | Export posture |
|-------|------------------------------|----------------|
| migratable | `workspace_primary_context_files`, `agent_memory_files_like_runtime` | Intended for family package |
| runtimeLocal | `session_transcripts`, `gateway_runtime_caches` | Omit or rebuild on import |
| nonCopyable | `secret_values`, `host_bound_credentials`, `gateway_auth_tokens`, `device_pairing_state` | Never copy — reissue (OpenBao / pairing) |

## Non-goals (MVP3)

- No tar/rsync of `~/.openclaw` or live session dump
- No secret values in any future package (reissue on restore)
- No Migratable Instance State Contract (that is R4.1)

## Operator surface

```text
python hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py export-state ...
```

Exits non-zero with a stable stub message until R4 implements the primitive.
