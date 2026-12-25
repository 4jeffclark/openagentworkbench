# OAW OS — agent notes

- **This repository is the Open Agent Workbench OS.** Live product work happens
  under `foundry/`, `forge/`, `hq/` (including `hq/hq-tools/`), plus
  roadmap/docs. Operator instance state (casts, forged definitions, inventory,
  bindings, lineage) belongs in a separate instance checkout (see
  `templates/instance/`).
- **Roots:** OS marker `oaw.os.yaml` (`OAW_OS_ROOT`); instance marker
  `oaw.instance.yaml` (`OAW_INSTANCE_ROOT`). Environment variables win;
  otherwise tools walk from the caller and cwd. Implementation:
  `hq/hq-tools/lib/paths.py`. The instance marker's top-level `name` is the
  operator brand (`instance_name()`). Combined checkouts are valid.
  `resolve_content()` falls back to `hq/hq-tools/testdata/` when no instance
  is present.
- **Product definition (landing):** `docs/Open-Agent-Workbench-Product-Documentation.md`
  — Overview = observable product behavior; Architecture = platform map;
  Implementation = current build + in-place stubs. Folder READMEs are purpose
  notes + pointers into that document.
- **Naming:** product is Open Agent Workbench (OAW). Lifecycle layers stay
  `foundry/`, `forge/`, and `hq/`. Catalog → Bench → Operations is not used.
  Schema `$id`s use `https://openagentworkbench.org/schemas/…`. Live tokens:
  `operator-tenant`, `managed-infra`, `oaw-employee` / `oaw-hqops`,
  `oaw_employee_sysadmin`, `oaw/commission`, `secret/oaw/…`. Rejected
  vocabulary (do not reintroduce): UCAP, ingots. In prose, name the behaviors
  standard PABS (not PACS).
- **Roadmap:** `docs/Open-Agent-Workbench-Product-Roadmap.md` (forward-looking
  sequencing; not a live private-lab runbook).
- **PAC:** Portable Agent Commons lives in the standalone
  [portableagentcommons](https://github.com/4jeffclark/portableagentcommons)
  repository (`pabs/`, `pasw/`). Do not vendor it back into this OS. Do not
  modify that repository from this work.
- **Casts are agent-agnostic.** Foundry does not assign agent names. Forge
  names archetypes (`baseline`, `hqops`, or a product persona).
- **Managed adapters:** OpenClaw and Hermes are CLI-first; official
  `install.sh` for Hermes; no `hermes claw migrate` on the managed path.
  No-regression baselines live in the **instance**.
- Do not recreate an in-repo secrets vault under `hq/`; cast/forged material
  must stay secret-free.
- **Compute management is an HQ operator task** (today: human operator). Agents
  must not create/destroy/rollback VMs or containers. Humans add/retire
  inventory rows for preprovisioned LXC. HQ automation consults inventory and
  may maintain status/slots only. Hypervisor (Proxmox) create/destroy is
  Release R2.6 — not freestyle VM lifecycle.
