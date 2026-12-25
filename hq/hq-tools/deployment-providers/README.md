# deployment-providers

HQ deployment providers enact **tenancy sinks**. They are distinct from runtime adapters.

| Provider | Tenancy | Operability | Sink |
|----------|---------|-------------|------|
| `managed-infra/` | `operator-tenant` | `managed` | Assume preprovisioned hosts + inventory status (MVP5.6); Proxmox create deferred to Release |
| `git-kit-issued/` | `customer-tenant` (also `operator-tenant` kit publish) | `issued` | Commit-locked commission kit (MVP5.12) |

**Product definition:** [`docs/Open-Agent-Workbench-Product-Documentation.md`](../../../docs/Open-Agent-Workbench-Product-Documentation.md) — Architecture → Placement; Implementation → Deployment providers.

Schema: `hq/hq-tools/schemas/deployment-provider.schema.json`.
