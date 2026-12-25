# openclaw adapter — operator runbook

**Product definition:** [`docs/Open-Agent-Workbench-Product-Documentation.md`](../../../../docs/Open-Agent-Workbench-Product-Documentation.md) — Implementation → HQ → OpenClaw adapter.  
**Spiral status:** [`docs/Open-Agent-Workbench-Product-Roadmap.md`](../../../../docs/Open-Agent-Workbench-Product-Roadmap.md) §19 MVP3.

Turn a **forged agent** plus **bindings** into a live OpenClaw agent on a target host.

You run this from your **workstation** (Cursor) or from **hq-host** as `<agent-user>`. The script SSHs to the agent host as `<agent-user>`. When `openbao.enabled` is set, the field SSH private key is AppRole-fetched from OpenBao — from the workstation use `viaSsh` to hq-host; **on hq-host omit `viaSsh`**. Do not put secret values in bindings. Bindings and forged definitions live under `$OAW_INSTANCE_ROOT`; adapter CLIs live under `$OAW_OS_ROOT`.

**Compute:** VM/CT create, destroy, and template rollback are HQ operator tasks. For greenfield proofs, wait for template restore, then run this adapter.

**All input paths are required.** There are no default forged/bindings/staging paths.

CLI commands are **verb-object** and map to roadmap adapter primitives where applicable.

| Command | Primitive / role |
|---------|------------------|
| `render-staging` | Local forge+bindings → staging artifacts |
| `install-runtime` | `installRuntime` |
| `provision-host` | `provisionHostRequirements` — Caddy TLS (forge-independent default) |
| `approve-devices` | Approve pending pairings via bindings (default: Control UI only) |
| `approve-control-ui` | One-shot: `--host` → approve latest Control UI pairing |
| `materialize-instance` | install + **connectivity** + configure + materializeFiles + provision-host + approve-devices |
| `validate-runtime` | `validate` (includes caddy TLS when enabled) |
| `commission-smoke` | `commissionDialogue` (L0 marker) |
| `commission-suite` | MVP4.7 cross-runtime suite (L0–L3; optional L4) |
| `interview-agents` | Comparative multi-host interview → MD report (shared) |
| `export-state` | `exportState` — **MVP3.4 stub** (exit 3; OpenClaw→OpenClaw continuity = R4) |
| `import-state` | `importState` — **MVP3.4 stub** (exit 3; OpenClaw→OpenClaw continuity = R4) |
| `show-control-ui-url` | Print HTTPS Control UI URL + token |
| `show-host-checklist` | Operator notes |
| `materialize-all` | Full pipeline + receipt |

**State continuity (MVP3.4):** `state-export/` and `state-import/` declare the interface only. Do not expect a package or host migration. Normative live migration is Release Spiral R4.

TLS/HTTPS Control UI is **adapter host behavior**, not forge content. Default on unless `hostProvision.caddyTlsTerminator` is `false`. Pending device pairings are auto-approved when present (`autoApproveDevices`, default true); use `approve-devices --wait 120` after opening the browser if nothing is pending yet.

## Big picture

```text
  Foundry cast          Forge                    HQ bindings              This adapter
  oaw-employee    ->    baseline forged-agent.json   +  oc0N.baseline.json   ->   materialize.py
  (intent only)         (named archetype)           (host, peers,         |
  intelligence +        connectivity classes        OpenBao, LiteLLM)     v
  connectivity          (hand-composed today)                    install-runtime
                                                                  connectivity enactment
                                                                  onboard + config set
                                                                  materializeFiles
                                                                  provision-host (Caddy TLS)
```

## Workflow

From **repo root**. Copy a tracked `*.example.json` to a gitignored `*.json` and set `openbao.viaSsh.sshKeyPath` for the workstation→hq-host hop.

### A. `render-staging` (local)

```powershell
python hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py render-staging `
  --forged forge/ops/agents-forged/baseline/forged-agent.json `
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/agent-host-02.baseline.json `
  --staging hq/ops/runtime/openclaw/staging/baseline
```

### B. `install-runtime` (SSH)

```powershell
python hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py install-runtime `
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/agent-host-02.baseline.json
```

### C. `materialize-instance` (SSH)

Requires `--forged` so connectivity classes can be enacted. Includes Caddy TLS by default (Appendix E `tls internal` → `127.0.0.1:18789`).

```powershell
python hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py materialize-instance `
  --forged forge/ops/agents-forged/baseline/forged-agent.json `
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/agent-host-02.baseline.json `
  --staging hq/ops/runtime/openclaw/staging/baseline
```

Optional: `--skip-host-provision`, `--force-host-provision`, `--skip-connectivity`.

### D. `provision-host` / `approve-devices`

```powershell
python hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py provision-host `
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/agent-host-02.baseline.json

# One-shot after Control UI shows pairing pending:
python hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py approve-control-ui `
  --host 192.0.2.6 `
  --ssh-key "C:/Users/operator/.ssh/oaw-access"

# Or via bindings (optional --wait):
python hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py approve-devices `
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/agent-host-02.baseline.json
```

`approve-control-ui` only needs `--host` (+ optional `--ssh-key` / `--ssh-user`). Approves the latest pending Control UI / webchat pairing once — no wait loop. Does **not** set `dangerouslyDisableDeviceAuth`.

### E. Control UI URL

```powershell
python hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py show-control-ui-url `
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/agent-host-02.baseline.json
```

Example: `https://192.0.2.6/?token=…` (accept `tls internal` warning once; may need `openclaw devices approve`).

### F. `validate-runtime` / `commission-smoke`

```powershell
python hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py validate-runtime `
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/agent-host-02.baseline.json

python hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py commission-smoke `
  --forged forge/ops/agents-forged/baseline/forged-agent.json `
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/agent-host-02.baseline.json
```

### G. Full pipeline (`materialize-all`)

```bash
python3 hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py materialize-all \
  --forged forge/ops/agents-forged/baseline/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.json \
  --staging hq/ops/runtime/openclaw/staging/baseline-agent-host-01
```

`--staging` is a label; CLI appends `-YYYYMMDDTHHMMSSZ`. Pipeline: render → materialize-instance (incl. Caddy) → validate → commission-smoke → **commission-suite** → receipt. Expect `SSH key: injected from OpenBao` and a `connectivity:` phase. Peer SSH uses Host aliases (`ssh agent-host-03`). Normative detail: Product Documentation, Appendix Implementation.D.

### H. MVP3.5 stubs + hq-host local exec — proven 2026-07-22

**agent-host-01 / baseline** is the no-regression baseline (smoke **and** MVP4.7 `commission-suite`). **agent-host-02** was used for differential stubs. Spiral exit evidence: roadmap §19 MVP3.5 / Product Documentation Appendix Implementation.G §H.13; MVP4.8 dual-runtime suite: `hq/hq-tools/runtime-adapters/hermes/evidence/mvp4.8/`.

| Forge | Connectivity | Expect on clean agent-host-02 |
|-------|--------------|----------------------|
| `baseline-employee-stub` | `hq_administration` only | inbound authorized_keys; **no** OAW sysadmin peer-config enact from this run |
| `baseline-admin-stub` | + `oaw_employee_sysadmin` | inbound + outbound peer SSH |

Enactment does **not** uninstall prior sysadmin artifacts. For the employee-stub negative proof, restore agent-host-02 to the OAW host template first (HQ operator compute task). Template may already ship `~/.ssh/oaw-access`; assert absence of the OAW connectivity enact marker in `~/.ssh/config`, not absence of the key file.

From **hq-host** (temporary `<oaw-os-root>` checkout), copy a `hq-host.local.*.example.json` (no `viaSsh`). Unseal OpenBao first if sealed after reboot.

```bash
cp hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-02.baseline-employee-stub.example.json \
   hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-02.baseline-employee-stub.json

python3 hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py materialize-all \
  --forged forge/ops/agents-forged/baseline-employee-stub/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-02.baseline-employee-stub.json \
  --staging hq/ops/runtime/openclaw/staging/baseline-employee-stub-agent-host-02
```

Then the admin stub (same host is fine after employee proof):

```bash
python3 hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py materialize-all \
  --forged forge/ops/agents-forged/baseline-admin-stub/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-02.baseline-admin-stub.json \
  --staging hq/ops/runtime/openclaw/staging/baseline-admin-stub-agent-host-02
```

Baseline smoke (no rematerialize required if agent-host-01 already live):

```bash
python3 hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py commission-smoke \
  --forged forge/ops/agents-forged/baseline/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.json
```

MVP4.7 commissioning suite (after forge v0.3.0 rematerialize):

```bash
python3 hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py commission-suite \
  --forged forge/ops/agents-forged/baseline/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.json
```

Full rematerialize + suite: see `hq/hq-tools/runtime-adapters/hermes/evidence/mvp4.8/OPERATOR-RUNBOOK.md`.
**Control UI note:** model picker / session switch is authoritative. Chat self-report of “which model am I?” can conflate `agents.defaults.model.primary` with the session pin — OpenClaw quirk; finesse later. Prefer UI, latency, or CLI `models status` / agent JSON meta.

One-shot device pairing after opening the UI:

```bash
python3 hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py approve-control-ui \
  --host 192.0.2.7 \
  --ssh-key ~/.ssh/oaw-access
```

### I. State stubs (`export-state` / `import-state`) — MVP3.4

Declared only. Both commands exit `3` until Release Spiral R4 implements OpenClaw→OpenClaw continuity. See `state-export/` and `state-import/`.

```powershell
python hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py export-state
python hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py import-state
```
