# shared adapter surface

Cross-runtime helpers HQ adapters may import.

**Product definition:** [`docs/Open-Agent-Workbench-Product-Documentation.md`](../../../../docs/Open-Agent-Workbench-Product-Documentation.md) — Implementation → HQ → Shared adapter surface.

| Module | Role |
|--------|------|
| `commission_suite.py` | Commissioning suite load/score |
| `artifact_stamp.py` | UTC stamps for staging/provenance |
| `interview_agents.py` + `bin/interview-agents.py` | Comparative multi-host interview |
| `interview_scripts/baseline-comparative-v1.json` | Default interview script |

## interview-agents (operator)

```bash
export OAW_OS_ROOT=/path/to/openagentworkbench
export OAW_INSTANCE_ROOT=/path/to/oaw-instance
cd "$OAW_INSTANCE_ROOT"

python3 "$OAW_OS_ROOT/hq/hq-tools/runtime-adapters/shared/bin/interview-agents.py" \
  --forged forge/ops/agents-forged/baseline/forged-agent.json \
  --agent openclaw:agent-host-01=hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.json \
  --agent hermes:runtime-01=hq/hq-tools/runtime-adapters/hermes/bindings/hq-host.local.runtime-01.baseline.json \
  --include-host agent-host-01,runtime-01 \
  --tier markers --tier foundation
```

Default output: `$OAW_INSTANCE_ROOT/hq/ops/health-checks/interview-agents-<scriptId>-YYYYMMDDTHHMMSSZ.md` (+ `.json`).

Also available as `interview-agents` on both adapter `materialize.py` CLIs.

| Flag | Purpose |
|------|---------|
| `--agent RUNTIME[:LABEL]=PATH` | Repeatable target (openclaw\|hermes) |
| `--include-host a,b` | Keep agents whose label / instanceId / peer alias / IP match |
| `--tier markers\|foundation\|operator` | Repeatable filter (default: all tiers) |
| `--only Q1,Q9` | Question id filter |
| `--out-dir` | Stamped report directory (default: `hq/ops/health-checks`) |
| `--out` | Explicit Markdown path |
| `--dry-run` | Resolve plan only |

Console output is a live sysadmin transcript. Model-matrix runner: `hq/hq-tools/control-plane/run-model-matrix-interview.sh` (combined summary-first report; `PUSH_ORIGIN=0` to skip git push).
