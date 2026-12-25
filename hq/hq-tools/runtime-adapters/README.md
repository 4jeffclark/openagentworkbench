# runtime-adapters

HQ-owned runtime materialization packages. HQ selects and invokes adapters; packages stay separately versionable from other HQ tooling.

**Product definition:** [`docs/Open-Agent-Workbench-Product-Documentation.md`](../../../docs/Open-Agent-Workbench-Product-Documentation.md) — Implementation → HQ → Runtime Adapters; Architecture → Placement.

Layout:
- `openclaw/` — OpenClaw adapter (`operability.supported: managed`)
- `hermes/` — Hermes adapter (`operability.supported: managed`)
- `cursor/` — Cursor issued-seat adapter (`operability.supported: issued`)
- `shared/` — cross-adapter helpers (commission suite, interview-agents)

Adapters declare `operability.supported`, `featuresProvided`, and pathway inventories. **Deployment providers** (host provision / kit publish) live under `hq/hq-tools/deployment-providers/`, not here.
