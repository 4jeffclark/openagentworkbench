# Hermes state-import (MVP4.6 stub)

**Primitive:** `importState`  
**Status:** unimplemented stub (MVP4.6)  
**Normative continuity:** Release Spiral R4

Declares the Hermes adapter interface for same-runtime restore and host-migration target apply. No package is consumed in MVP4.

## Scope

| Intent | In stub? | Notes |
|--------|----------|-------|
| Same-runtime restore | declared | Hermes→Hermes family only |
| Host-migration target | declared | like-runtime hosts only |
| Cross-runtime import | **out** | re-materialize from forged + bindings |
| Secret restore from package | **out** | reissue via OpenBao |

## Operator surface

```text
python hq/hq-tools/runtime-adapters/hermes/bin/materialize.py import-state
```

Exits `3` with a stable stub message until R4 implements the primitive.
