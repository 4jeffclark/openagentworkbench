# cursor

Issued-seat runtime adapter (MVP5 Track C).

- **Operability:** `issued` only
- **materializeFiles sink:** commission kit (not SSH)
- **HQ commissionDialogue:** absent — human-guided prove after claim
- **Secret inject:** claim-time (refs in kit; values never in kit)

## Commands

```bash
# Orchestrated issue (mediate → kit → publish lock → lineage)
python hq/hq-tools/control-plane/deploy/bin/issue-cursor-seat.py \
  --request hq/hq-tools/control-plane/placement/examples/deployment-request.hqops-cursor.json \
  --bindings hq/hq-tools/runtime-adapters/cursor/bindings/hqops.claim.example.json \
  --local-git-commit

# Validate kit
python hq/hq-tools/runtime-adapters/cursor/bin/validate-kit.py --kit <kit-dir>

# Claim into a vanilla Cursor project (not this monorepo)
python hq/hq-tools/runtime-adapters/cursor/bin/claim-kit.py \
  --kit <kit-dir> --target /path/to/vanilla-project
```

**Product definition:** [`docs/Open-Agent-Workbench-Product-Documentation.md`](../../../../docs/Open-Agent-Workbench-Product-Documentation.md) — Architecture → Placement; Implementation → Runtime Adapters → Cursor.
