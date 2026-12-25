# Forge

Compose casts and inventories into a versioned, runtime-neutral **Forged Agent Definition** (inert bench artifact).

**Product definition:** [`docs/Open-Agent-Workbench-Product-Documentation.md`](../docs/Open-Agent-Workbench-Product-Documentation.md) — Implementation → Forge.

Layout:
- `schemas/` — Forged Agent Definition schema
- `bin/snapshot-forged.py` — UTC snapshot helper (writes into the instance tree)
- `forge-docs/`, `forge-tools/` — soft stubs

Operator forged archetypes live in an **instance** checkout under
`$OAW_INSTANCE_ROOT/forge/ops/`, not in this OS tree. OS self-checks use
fixtures in `hq/hq-tools/testdata/forge/ops/`.
