# Foundry

Curate reusable **semantic** agent material (casts, inventories, persona/capability definitions).

**Product definition:** [`docs/Open-Agent-Workbench-Product-Documentation.md`](../docs/Open-Agent-Workbench-Product-Documentation.md) — Implementation → Foundry.

Layout:
- `schemas/` — cast schema
- `foundry-docs/`, `foundry-tools/` — soft stubs

Operator casts and inventories live in an **instance** checkout under
`$OAW_INSTANCE_ROOT/foundry/ops/` (see [`oaw.os.yaml`](../oaw.os.yaml)),
not in this OS tree. OS self-checks use fixtures in
`hq/hq-tools/testdata/foundry/ops/`.
