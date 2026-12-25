# Open Agent Workbench

Open Agent Workbench (OAW) is an **open agent operating system**: frameworks for
curating, composing, and operating persistent named digital employees, plus HQ
scripting that materializes those employees onto runtimes.

This repository is generic and installable. It does **not** hold operator
instance state (casts, forged ids, compute inventory, bindings, lineage). Start
an instance from [`templates/instance/`](templates/instance/).

Product definition: [`docs/Open-Agent-Workbench-Product-Documentation.md`](docs/Open-Agent-Workbench-Product-Documentation.md).
Roadmap: [`docs/Open-Agent-Workbench-Product-Roadmap.md`](docs/Open-Agent-Workbench-Product-Roadmap.md).
Site: [openagentworkbench.org](https://openagentworkbench.org).
License: [Apache-2.0](LICENSE).

> *"Not everyone can be Batman, sir. But everyone can have an Alfred."*

Alfred is the reference employee persona. Instance names use `{givenName}.{nnn}`
(for example Alfred.001). OS fixtures use clean archetype ids (`baseline`,
`hqops`).

## OS and instance

| Root | Marker file | Environment override |
|------|-------------|----------------------|
| OS (this repository) | `oaw.os.yaml` | `OAW_OS_ROOT` |
| Instance | `oaw.instance.yaml` | `OAW_INSTANCE_ROOT` |

Environment variables win. Otherwise HQ tools walk from the calling file and
the current working directory (`hq/hq-tools/lib/paths.py`). A combined tree
(both markers, or instance folders under the OS checkout) is valid.

The instance marker's top-level `name` field is the operator brand. Tools read
it with `instance_name()` and must not hardcode a product or tenant display
name.

Instance-relative content is resolved by `resolve_content()`, which falls back
to `hq/hq-tools/testdata/` so OS-level checks run without an instance.

## Naming

- Product name: **Open Agent Workbench (OAW)**. Schema `$id`s use
  `https://openagentworkbench.org/schemas/…`.
- Lifecycle layers stay `foundry/`, `forge/`, and `hq/`. Catalog → Bench →
  Operations is not used.
- The managed digital-employee metaphor is the product voice (persistent named
  assistants, `{givenName}.{nnn}`, Alfred as the reference persona). Factory
  metaphors are not used as new product language.
- Live tokens: placement tenancy `operator-tenant` / `customer-tenant`;
  managed-field provider `managed-infra`; casts `oaw-employee` / `oaw-hqops`;
  connectivity `hq_administration` / `oaw_employee_sysadmin`; LiteLLM virtuals
  `oaw/commission` / `oaw/smoke-local`; OpenBao paths `secret/oaw/…`. These
  are not the operator brand (`instance_name()`).
- Do not reintroduce rejected vocabulary: UCAP, ingots. In prose, name the
  behaviors standard **PABS** (not PACS).

## Quickstart

1. Clone the OS and copy the blank instance template:

```bash
git clone https://github.com/4jeffclark/openagentworkbench.git
cp -R openagentworkbench/templates/instance my-oaw-instance
```

2. Point HQ tools at both trees:

```bash
export OAW_OS_ROOT=/path/to/openagentworkbench
export OAW_INSTANCE_ROOT=/path/to/my-oaw-instance
```

Marker files `oaw.os.yaml` and `oaw.instance.yaml` also let tools walk up from
the current directory when the env vars are unset.

3. Run OS self-checks (no instance required for Track A; Track B/C skip without one):

```bash
python hq/hq-tools/lib/paths.py
python hq/hq-tools/control-plane/placement/examples/selfcheck.py
python hq/hq-tools/scripts/check-generalization.py
python hq/hq-tools/control-plane/deploy/examples/selfcheck.py
python hq/hq-tools/control-plane/deploy/examples/selfcheck-track-c.py
```

## Layout

| Path | Role |
|------|------|
| `foundry/` | Cast and inventory **frameworks** (schemas, docs). Operator casts live in `$OAW_INSTANCE_ROOT/foundry/ops/`. |
| `forge/` | Forged Agent Definition **frameworks** (schemas, snapshot tools). Operator forged ids live in `$OAW_INSTANCE_ROOT/forge/ops/`. |
| `hq/hq-tools/` | Control plane, runtime adapters, deployment providers |
| `templates/instance/` | Blank instance starter (`oaw.instance.yaml` + empty ops folders) |
| `oaw.os.yaml` | Marker file: this tree is an OS checkout (`OAW_OS_ROOT`) |
| `docs/Open-Agent-Workbench-Product-Documentation.md` | Product definition |
| `docs/Open-Agent-Workbench-Product-Roadmap.md` | Forward-looking roadmap |

## Running tools against an instance

```bash
export OAW_OS_ROOT=/path/to/openagentworkbench
export OAW_INSTANCE_ROOT=/path/to/my-oaw-instance
python hq/hq-tools/lib/paths.py
python hq/hq-tools/control-plane/placement/examples/selfcheck.py
```

OS-level self-checks use fixtures under `hq/hq-tools/testdata/` when no instance
is present. Track B/C checks skip unless `OAW_INSTANCE_ROOT` is set.

## Related standards

Portable Agent Commons (PAC) is a companion open-standards umbrella, not part
of this OS tree:

- [4jeffclark/portableagentcommons](https://github.com/4jeffclark/portableagentcommons)

PAC archives use `.pac.zip` / `.pac.gz` / `.pacx` (not a bare `.pac` extension).
PASW (Portable Agent Shared Workspace) lives in that repository under
[`pasw/`](https://github.com/4jeffclark/portableagentcommons/tree/main/pasw).
PABS (Portable Agent Behaviors Stack) lives under
[`pabs/`](https://github.com/4jeffclark/portableagentcommons/tree/main/pabs).
OAW references or consumes those standards; it does not host or vendor them.
