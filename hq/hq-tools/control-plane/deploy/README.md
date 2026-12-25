# deploy

HQ deploy orchestration (MVP5 Tracks B + C). CLIs live here; lineage receipts land in `hq/ops/lineage/` (gitignored).

**Track B — managed field:** assumes **preprovisioned** inventory hosts. Does not create or retire LXC containers.

**Track C — issued seats:** mediates → issues Cursor commission kit → content-hash lock → lineage. Claim is a separate CLI into a vanilla project.

**Product definition:** [`docs/Open-Agent-Workbench-Product-Documentation.md`](../../../../docs/Open-Agent-Workbench-Product-Documentation.md) — Architecture → Placement; Implementation → Deployment providers / Cursor adapter.

```bash
# Track B dry-run (OpenClaw or Hermes — requests live under placement/examples/)
python hq/hq-tools/control-plane/deploy/bin/deploy-managed-field.py \
  --request hq/hq-tools/control-plane/placement/examples/deployment-request.baseline-field-openclaw.json \
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.example.json \
  --hostname agent-host-01 \
  --dry-run

python hq/hq-tools/control-plane/deploy/bin/deploy-managed-field.py \
  --request hq/hq-tools/control-plane/placement/examples/deployment-request.baseline-field-hermes.json \
  --bindings hq/hq-tools/runtime-adapters/hermes/bindings/hq-host.local.runtime-01.baseline.example.json \
  --hostname runtime-01 \
  --dry-run

# Track C issue (with local git lock)
python hq/hq-tools/control-plane/deploy/bin/issue-cursor-seat.py \
  --request hq/hq-tools/control-plane/placement/examples/deployment-request.hqops-cursor.json \
  --bindings hq/hq-tools/runtime-adapters/cursor/bindings/hqops.claim.example.json \
  --local-git-commit
```

Lineage receipts: `hq/ops/lineage/` (gitignored).

Self-checks (CI/dev harnesses, not MVP5 test-plan proof):
- Track B: `python hq/hq-tools/control-plane/deploy/examples/selfcheck.py`
- Track C: `python hq/hq-tools/control-plane/deploy/examples/selfcheck-track-c.py`
