# placement

HQ placement mediation + cast→allowed-placements checks (MVP5 Track A).

**Product definition:** [`docs/Open-Agent-Workbench-Product-Documentation.md`](../../../../docs/Open-Agent-Workbench-Product-Documentation.md) — Architecture → Placement.

| Path | Role |
|------|------|
| `mediate.py` | Library: allowed/forbidden placement × adapter × provider → mediation result |
| `cast_constraints.py` | Library: cast `placement.allowed*` intersection vs forge `allowedPlacements` |
| `bin/mediate.py` | Mediation CLI |
| `bin/check-allowed-placements.py` | Cast-constraint CLI |
| `examples/` | Deployment-request examples (all runtimes) + selfcheck fixtures |

```bash
python hq/hq-tools/control-plane/placement/bin/mediate.py \
  --forged forge/ops/agents-forged/baseline/forged-agent.json \
  --row oaw-managed-full-field \
  --adapter hq/hq-tools/runtime-adapters/openclaw/adapter.yaml \
  --provider hq/hq-tools/deployment-providers/managed-infra/provider.json

python hq/hq-tools/control-plane/placement/bin/check-allowed-placements.py \
  --forged forge/ops/agents-forged/hqops/forged-agent.json
```

`mediate.py` exits `2` when outcome is `incompatible` (including author-forbidden rows).  
`check-allowed-placements.py` exits `2` when allowed placements violate cast intersection without `provenance.placementOverride`.
