# Blank OAW instance

This directory is a starter for a new Open Agent Workbench **instance**.

The OS (schemas, adapters, HQ tools) lives in a separate checkout marked by
`oaw.os.yaml`. This tree holds operator state only.

```bash
export OAW_OS_ROOT=/path/to/openagentworkbench
export OAW_INSTANCE_ROOT=/path/to/this-instance
python "$OAW_OS_ROOT/hq/hq-tools/lib/paths.py"
```

| Path | Role |
|------|------|
| `oaw.instance.yaml` | Marker + operator brand (`name`) |
| `foundry/ops/` | Casts and inventories |
| `forge/ops/` | Forged agent definitions |
| `hq/ops/` | Compute inventory, bindings, lineage, receipts |

OS-level checks use fixtures under `hq/hq-tools/testdata/` when no instance
is present.
