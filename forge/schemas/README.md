# Forge schemas

**Product definition:** [`docs/Open-Agent-Workbench-Product-Documentation.md`](../../docs/Open-Agent-Workbench-Product-Documentation.md) — Implementation → Forge → Manifest / Schema; Architecture → Placement.

| Schema | Role |
|--------|------|
| `forged-agent-definition.schema.json` | `schemaVersion` `0.4.0` — identity, context, intelligence, connectivity, compatibility, **allowedPlacements**, optional **forbiddenPlacements**, instance-state, optional `provenance.placementOverride`. No secret catalogs. |
| `placement-vocabulary.json` | Shared Forge↔HQ placement axis tokens, allowed/forbidden row `$defs`, and **castPlacementConstraints** (MVP5.1). |
