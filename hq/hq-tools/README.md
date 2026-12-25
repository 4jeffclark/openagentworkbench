# hq-tools

Executable HQ implementation. Prefer adapter primitives over hard-coding runtime CLIs. Do not put live inventory, lineage, or receipts here — those belong in `$OAW_INSTANCE_ROOT/hq/ops/`.

**Product definition:** [`docs/Open-Agent-Workbench-Product-Documentation.md`](../../docs/Open-Agent-Workbench-Product-Documentation.md) — Implementation → HQ.

| Path | Role |
|------|------|
| `runtime-adapters/` | OpenClaw, Hermes, Cursor, shared — HQ selects and invokes |
| `deployment-providers/` | `managed-infra` (managed assume); `git-kit-issued` (kit publish) |
| `control-plane/` | Placement mediation, managed-field deploy, issued-seat issue |
| `secrets/` | OpenBao + LiteLLM operator scripts and no-secret catalog mirrors |
| `schemas/` | HQ JSON Schema contracts |
| `lib/paths.py` | Repo / ops / tools path helpers |

Operator entry CLIs (from repo root):

```bash
python hq/hq-tools/control-plane/placement/bin/mediate.py --help
python hq/hq-tools/control-plane/placement/bin/check-allowed-placements.py --help
python hq/hq-tools/control-plane/deploy/bin/deploy-managed-field.py --help
python hq/hq-tools/control-plane/deploy/bin/issue-cursor-seat.py --help
python hq/hq-tools/deployment-providers/managed-infra/bin/inventory-host.py list
```
