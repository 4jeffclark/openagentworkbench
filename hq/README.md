# HQ

Instantiate, deploy, commission, and operate agent instances. HQ **selects/invokes** runtime adapters and deployment providers. Executable implementation lives in **`hq-tools/`**. Live work product lives in the **instance** `hq/ops/` tree (`OAW_INSTANCE_ROOT`).

**Product definition:** [`docs/Open-Agent-Workbench-Product-Documentation.md`](../docs/Open-Agent-Workbench-Product-Documentation.md) — Implementation → HQ; Architecture → Placement.

| Tree | Role |
|------|------|
| `hq-tools/` | All executable implementation (adapters, providers, control-plane CLIs, secrets helpers, HQ schemas) |
| `ops/` | Not in this OS repo. Instance workspace: inventory, lineage, receipts, kits |
| `hq-docs/` | OS notes; operator cheatsheets and host reference-configs live in the instance |

**Compute:** Humans create/destroy LXC and add/retire inventory rows. `managed-infra` **assumes** preprovisioned hosts and may update inventory status/slots. Hypervisor (Proxmox) automation is deferred to Release R2.6. Template rollback remains an HQ operator task.
