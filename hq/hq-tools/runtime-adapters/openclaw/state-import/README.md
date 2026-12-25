# OpenClaw state-import (MVP3.4 stub)

**Primitive:** `importState`  
**Status:** unimplemented stub (MVP3.4)  
**Normative continuity:** Release Spiral R4

Declares the OpenClaw adapter interface for same-runtime restore and host-migration target apply. No package is consumed in MVP3.

## Scope

| Intent | In stub? | Notes |
|--------|----------|-------|
| Same-runtime restore | declared | OpenClaw→OpenClaw family only |
| Host-migration target | declared | like-runtime hosts only |
| Fresh materialize | **not this primitive** | use `materialize-instance` / `materialize-all` |
| OpenClaw←Hermes (or unlike) | **out** | definition portability = re-materialize, not state import |

## Class map (from forged `instanceState` sketch)

Symmetric with `../state-export/`. On a future import:

| Class | Import posture |
|-------|----------------|
| migratable | Restore into target OpenClaw workspace / family paths |
| runtimeLocal | Leave empty or regenerate (do not require package contents) |
| nonCopyable | Reissue via OpenBao / device pairing / host bindings — never restore copied secrets |

## Non-goals (MVP3)

- No restore of live gateway auth tokens or device pairing state
- No cross-runtime state remapping
- No live cutover / duplicate-authority checks (R4.4–R4.5)

## Operator surface

```text
python hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py import-state ...
```

Exits non-zero with a stable stub message until R4 implements the primitive.
