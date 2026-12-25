# hermes adapter — operator runbook

**Product definition:** [`docs/Open-Agent-Workbench-Product-Documentation.md`](../../../../docs/Open-Agent-Workbench-Product-Documentation.md) — Implementation → HQ → Hermes adapter.  
**Operator sequence:** [Appendix Implementation.B (incl. B.6)](../../../../docs/Open-Agent-Workbench-Product-Documentation.md#appendix-implementationb--hermes-runtime-provisioning-evidence).  
**Spiral status:** [`docs/Open-Agent-Workbench-Product-Roadmap.md`](../../../../docs/Open-Agent-Workbench-Product-Roadmap.md) §19 MVP4.  
**Annexes:** `capability-profile.md`, `semantic-map.md`, `degradation-matrix.md`, `neutrality-stress.md`, `evidence/mvp4.8/`.

Materialize the same runtime-neutral **baseline** forged archetype onto Hermes. Do **not** use `hermes claw migrate` on the managed OAW path.

**Compute:** VM/CT create, destroy, and template rollback are HQ operator tasks.

## Layout

```text
hq/hq-tools/runtime-adapters/hermes/
  adapter.yaml
  capability-profile.md
  semantic-map.md
  bin/materialize.py
  lib/          # common, render, remote, openbao, connectivity
  bindings/*.example.json
  out/          # gitignored staging + receipts
```

## CLI (verb-object)

| Command | Primitive / role |
|---------|------------------|
| `render-staging` | Local forge+bindings → SOUL.md + AGENTS.md + cli-plan |
| `install-runtime` | `installRuntime` (official install.sh) |
| `materialize-instance` | install + connectivity + configure + materializeFiles |
| `validate-runtime` | `validate` (`hermes doctor`) |
| `commission-smoke` | `commissionDialogue` (L0 marker) |
| `commission-suite` | Cross-runtime suite (L0–L3; optional L4) |
| `interview-agents` | Comparative multi-host interview → MD report (shared) |
| `show-host-checklist` | Operator notes |
| `show-operator-surface` | Degraded Control UI → CLI/doctor |
| `materialize-all` | Full pipeline + receipt |
| `export-state` / `import-state` | Declared stub (exit 3) |

All input paths are required. No defaults.

### Proven path — hq-host local

Interactive SSH from hq-host uses permanent `~/.ssh/oaw-access` + Host aliases (`ssh runtime-01`). Adapter automation still AppRole-injects the ops key from OpenBao.

```bash
export OAW_OS_ROOT=<oaw-os-root>
export OAW_INSTANCE_ROOT=<oaw-instance-root>
cd "$OAW_INSTANCE_ROOT"
cp hq/hq-tools/runtime-adapters/hermes/bindings/hq-host.local.runtime-01.baseline.example.json \
   hq/hq-tools/runtime-adapters/hermes/bindings/hq-host.local.runtime-01.baseline.json
# OpenBao must be unsealed on hq-host
python3 "$OAW_OS_ROOT/hq/hq-tools/runtime-adapters/hermes/bin/materialize.py" materialize-all \
  --forged forge/ops/agents-forged/baseline/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/hermes/bindings/hq-host.local.runtime-01.baseline.json \
  --staging hq/ops/runtime/hermes/staging/baseline-runtime-01
```

`--staging` is a label; the CLI appends `-YYYYMMDDTHHMMSSZ` and embeds stamped forge/suite copies in that directory.

Normative CLI sequence: Product Documentation, Appendix Implementation.B.6.

### Workstation render-only example

```powershell
python hq/hq-tools/runtime-adapters/hermes/bin/materialize.py render-staging `
  --forged forge/ops/agents-forged/baseline/forged-agent.json `
  --bindings hq/hq-tools/runtime-adapters/hermes/bindings/runtime-01.baseline.example.json `
  --staging hq/ops/runtime/hermes/staging/baseline-runtime-01
```

Workstation full materialize: copy `runtime-01.baseline.example.json` → `runtime-01.baseline.json` and set `openbao.viaSsh.sshKeyPath`. Bindings live under `$OAW_INSTANCE_ROOT`.

## Pin / binding (adapter must honor)

| Item | Value |
|------|--------|
| Host | runtime-01 `192.0.2.14` (hermes02 spare) |
| Pin | Hermes Agent **v0.19.0 (2026.7.20)** |
| Profile | `baseline` → `~/.hermes/profiles/baseline`; `hermes profile use baseline` sticky default at materialize |
| Model | LiteLLM `oaw/commission` (≥64K backends; MVP5.16 gateway HA) |
| Tools | all toolsets disabled by default (`tools disable`, incl. file+terminal) |
| Gateway aliases | LiteLLM also accepts stripped ids (`qwen2.5:7b`, …) + `drop_params` |
| claw migrate | **Forbidden** on managed path |
