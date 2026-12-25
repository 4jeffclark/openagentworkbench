# control-plane

HQ orchestration CLIs: placement mediation and managed-field / issued-seat deploy.

**Product definition:** [`docs/Open-Agent-Workbench-Product-Documentation.md`](../../../docs/Open-Agent-Workbench-Product-Documentation.md) — Implementation → Placement Mediation; Deployment providers.

| Path | Role |
|------|------|
| `placement/` | `mediate.py`, `check-allowed-placements.py`, deployment-request examples |
| `deploy/bin/deploy-managed-field.py` | Mediate → inventory assume → materialize-all → lineage |
| `deploy/bin/issue-cursor-seat.py` | Mediate → kit → lock → issued lineage |
| `run-model-matrix-interview.sh` | Multi-model comparative interview runner (reports → `hq/ops/health-checks/`) |

Workspace outputs: `hq/ops/lineage/`, `hq/ops/runtime/`, `hq/ops/health-checks/`.
