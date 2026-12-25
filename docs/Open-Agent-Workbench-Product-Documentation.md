# Document Overview

**Document:** Open Agent Workbench Product Documentation
**Role:** Declarative product definition — what the product is, aims at, and currently builds.
**Companion:** [`Open-Agent-Workbench-Product-Roadmap.md`](./Open-Agent-Workbench-Product-Roadmap.md) is the forward-looking roadmap. This document is product definition: Overview (observable behavior), Architecture (platform map), and Implementation (current build + stubs).

**Source of truth:** This file. Folder READMEs under `foundry/`, `forge/`, and `hq/` are purpose notes and pointers into this document; they are not competing product definitions.

**OS vs instance:** [4jeffclark/openagentworkbench](https://github.com/4jeffclark/openagentworkbench) is the Open Agent Workbench **OS** (`OAW_OS_ROOT`, marker `oaw.os.yaml`): schemas, adapters, providers, and HQ tools. Operator state — casts, forged definitions, compute inventory, bindings, lineage — lives in a separate **instance** checkout (`OAW_INSTANCE_ROOT`, marker `oaw.instance.yaml`); start one from `templates/instance/`. Environment variables win; otherwise HQ tools walk from the caller and cwd (`hq/hq-tools/lib/paths.py`). Combined checkouts are valid. The instance marker's top-level `name` is the operator brand (`instance_name()`). `resolve_content()` falls back to `hq/hq-tools/testdata/` when no instance is present. Paths such as `foundry/ops/`, `forge/ops/`, and `hq/ops/` in the Implementation sections are instance paths unless noted as OS testdata.

**Supporting materials:** The roadmap and operator procedure notes under `$OAW_INSTANCE_ROOT/hq/ops/` complement this document. They must not redefine product shape in conflict with it.

**Authority map:**

| Concern                                               | Authoritative home                     |
| ----------------------------------------------------- | -------------------------------------- |
| Observable product behavior, journeys, metaphors      | Overview                               |
| Platform map (compute, software, network)             | Architecture                           |
| Current Materialization, CLIs, stubs, operator how-to | Implementation                         |
| Forward sequencing / package status                   | Roadmap (separate file)                |

**Stub vocabulary (Implementation only):**

| Marker                                    | Meaning                                                                                  |
| ----------------------------------------- | ---------------------------------------------------------------------------------------- |
| `Not Implemented.`                      | Capability is part of the product shape but not present in the current build.            |
| `Declared stub.`                        | Interface exists and refuses or is intentionally incomplete (e.g. CLI exit 3).           |
| `Rejected from product shape.`          | Explicit non-goal (e.g. Foundry config-patch inventories).                               |
| `See Roadmap.`                        | Ownership and sequencing live in the roadmap.                                            |
| `Platform (Architecture §…).`         | Component/topology lives in Architecture; Implementation records land status and how-to. |

---

# Overview

## Purpose

Open Agent Workbench (OAW) is an operating system for curating, deploying, and managing teams of high-quality AI assistants that live in their human's digital environment — for people who need agent-platform capability and workspace data sovereignty, without having to operate the AI stacks that already deliver that power. Workspace and relationship data remain with the agent's operating environment; OAW's product policy is not to share that data with third parties. Each agent can run on commercial models or OAW-hosted open models under a declared privacy posture, so cost and privacy remain configurable while minimizing capability trade-offs.

> **User Experience:** OAW turns interoperable agent technologies into a trusted, persistent, human-like working relationship that a non-technical person can acquire and use without seeing the machinery underneath.

OAW is a comprehensive technology and operating model for delivering persistent, human-like AI assistants to non-technical users inside their existing digital ecosystems. The intended customer experience is not “configure an agent stack.” It is closer to hiring, meeting, and developing a trusted digital employee: describe the help needed in natural language; select an existing assistant archetype or request a tailored one; connect the digital services the assistant may use; establish boundaries, approval preferences, and escalation rules; receive a commissioned assistant with a durable identity and working relationship; rely on OAW for supervision, support, upgrades, backup, migration, and eventual retirement. The underlying technology should largely disappear from the customer experience: customers should not need to understand models, containers, MCP servers, agent runtimes, skills implementations, workflow engines, vector databases, or infrastructure topology. See [Appendix Overview.A](#appendix-overviewa--purpose-bars-vision-clarity) for a more granular expression of product objectives and how they compare to other agentic AI projects.

> **Product Boundary:** OAW owns the managed digital-employee layer: curating personas and capabilities, composing casts into forged archetypes, and running the customer and supervisor relationships through the full lifecycle — onboarding, governance, learning back into definitions, and a coherent human experience over the machinery.

Below that layer it does not reinvent protocols, skill packaging, workflow engines, identity and policy platforms, secrets, artifact trust, telemetry, or infrastructure tooling; it profiles, composes, and governs established standards instead. In short, OAW invents only what expresses the product of a trusted digital employee; everything underneath stays adopted, not duplicated.

## Core Systems

**Foundry** (curate & template) → **Forge** (assemble & integrate) → **HQ** (instantiate, deploy & operate)

The three-layer metaphor defines the agent lifecycle:

- **Foundry** contains the raw materials (**inventories** of curated atomic behaviors and capabilities) and the **casts** (curated combinations of raw materials molded to desired components of persona in code). Casts are agent-agnostic: Foundry does not assign agent names.
- **Forge** assembles and integrates one or more casts to produce an instanceable, integrated agent persona in code — a runtime-neutral **Forged Agent Definition**. Agent names begin at Forge (and in HQ instances).
- **HQ** coordinates new forgings according to customer objectives, instances and deploys forged agents to production compute nodes, bootstraps the agent's implementation and integration to its runtime environment via **runtime adapters**, onboards the customer/agent relationship through a guided process, and manages the agent in an ongoing corporate employee/employer model.

The operational data dependency flow is Inventories(Foundry) → Casts(Foundry) → Forged Agent Archetypes(Forge) → Instanced Field Agent(HQ). HQ interacts with the entire data flow. Customers interact primarily with instantiated field agents, but they are also invited into the OAW metaphors themselves — Foundry, casts, Forge, employees, and HQ — as the product language that bridges non-technical intent and technical enactment.

**Runtime neutrality:** Foundry and Forge declare semantic intent. HQ selects and invokes a **runtime adapter** to materialize that intent onto a chosen agent platform. OAW's product intention is an **open-ended** catalog of adapters for agent-oriented platforms — spanning assistant/generic agent runtimes and coding-assistant runtimes — not a product bound to one vendor. Runtime-specific file contracts, installers, and control surfaces belong in adapters, not in casts or forged definitions.

**First three supported targets:** OpenClaw, Hermes, and Cursor. They illustrate both ends of that range (assistant/generic agent hosts and a coding-assistant seat). Further platforms follow the same adapter model as the catalog grows.

The responsibilities of each layer, in lifecycle order:

### Foundry — curate reusable material

Foundry develops, tests, and curates reusable semantic definitions:

- identity and organizational role;
- personality and interaction style;
- behavioral principles and policies;
- knowledge-source requirements;
- memory and continuity requirements;
- habits and proactive behavior;
- PABS (Portable Agent Behaviors Stack) capability dependencies;
- integration requirements;
- authority and approval expectations;
- escalation and supervisory relationships.

Foundry should increasingly distinguish semantic agent definitions from artifacts that merely serialize those definitions for a specific runtime.

### Forge — compose a runtime-neutral archetype

Forge combines casts and inventories into a coherent, versioned **Forged Agent Definition**. It should:

- resolve composition and precedence;
- validate semantic consistency;
- resolve and lock capability dependencies;
- record compatibility requirements;
- generate provenance and supply-chain metadata;
- remain independent of the selected execution runtime, host, customer credentials, and instance-specific state.

The Forge output is an inert archetype, not a running agent and not an OpenClaw workspace template.

### HQ — instantiate, deploy, and operate

HQ owns deployment context and the lifecycle of individual instances. It should:

- process approved lifecycle requests;
- select target runtime and infrastructure;
- evaluate compatibility;
- invoke runtime translation;
- provision compute, identity, integrations, secrets, and communication surfaces;
- deploy and commission the instance;
- monitor, patch, back up, restore, migrate, and retire it;
- preserve evidence, audit history, and lineage.

---

## Customer Journey

### 1. Request Submission - "I'd like to submit an OAW request"

A customer comes to OAW because they want help — a new digital employee, an existing forged employee deployed for them, or operational help with an employee they already have. They talk with HQ in ordinary language, using OAW's metaphors: Foundry, casts, Forge, forged employees, and HQ.

**Casts** are the role-shaped building blocks customers can choose from — bundles of skills, capabilities, and personality suited to a kind of help (for example a software developer, an investment coach, or a travel planner). A **forged employee** is a ready-made teammate already assembled from such casts.

In a typical intake, HQ helps them choose a path:

- **Select** from previously forged employees (ready archetypes such as Morgan, Investment Advisor), or
- **Compose** a new employee by choosing from available casts (for example employee baseline + `investment-advisor`)

The customer is not asked to configure runtimes, hosts, or secrets. Their job in this stage is to say what they need and confirm the direction.

### 2. Request recorded - Waiting for approval

Once the request is clear, HQ records it as a durable OAW request. The conversation may continue for clarification, but the customer should not have to re-explain the whole ask later from chat memory alone.

The customer experience here is simple: "OAW has my request."

### 3. Authorization - Someone says yes

Before work begins, an authorized party approves the request. Approval is a yes/no governance step — it is not the same as the employee appearing.

The customer may see status such as pending, approved, or declined. They should understand that approval means OAW is cleared to proceed, not that the employee is already live.

### 4. OAW prepares - Work in progress

After approval, OAW does the preparation work without requiring the customer to drive technical steps. Depending on the request, that may include forging a new employee from the chosen casts, or preparing an existing forged employee for deployment.

The customer experience is waiting with confidence: "HQ is preparing my employee."

### 5. Forging when needed - A new employee is created

If the customer composed from casts (or otherwise needs a new or revised archetype), Forge creates the forged employee — combining those skills, capabilities, and personality into one coherent teammate definition, not yet the live working relationship.

From the customer's point of view: OAW has built (or refreshed) the employee they asked for, ready to be brought into their environment.

### 6. Deployment and Commissioning - My employee comes to life

HQ brings the forged employee into service: standing them up in the customer's environment and making them reachable through the agreed communication surfaces (messaging, shared workspace, or other approved channels).

The customer experience is that their employee becomes available where they expect to talk — not that they provision channels, adapters, or hosts themselves. Channel setup is part of commissioning, not a separate customer chore.

### 7. Introduction and Handoff - Meeting the employee

When preparation is complete, HQ introduces the employee. The customer meets a ready teammate, not a construction site.

This is the handoff from setup to service.

### 8. Operations - Day-to-day partnership

Day to day, the customer works with their employee through the provisioned surfaces: asks, preferences, and trust accumulate in the relationship. HQ remains available for support and governance, but the normal posture is continuity of service rather than constant setup.

The employee reports to the customer for the work itself, and also reports into OAW's corporate structure as an employee of the company. That dual reporting is a customer benefit: the customer can escalate issues, ask for support, request changes in duties or behavior, and expect OAW to handle upgrades, supervision, and performance management behind the scenes — the way an employer stands behind a placed employee.

### 9. Retirement - A graceful ending

When the engagement ends, OAW retires the employee deliberately — explicit request, approval, and cleanup — rather than an abrupt or ambiguous disappearance. The customer should experience a clear ending and an orderly goodbye.

## Agent Journey

### 1. Persona Curation

An agent begins as a concept in the Foundry — a capability gap and a role to fill. Persona curation discovers reliable patterns for that role through living prototypes: a Developer Assistant who navigates Git workflows, an Investment Advisor who coaches portfolio literacy without acting as a broker, a Customer Assistant who manages schedules with grace, a Research Analyst who synthesizes across sources.

Curation iterates on behavior, boundaries, prompt structure, tool combinations, and context depth until the role is a working reference embodiment — the source from which Inventories extract reusable material. Runtime-specific installers, config patches, and host contracts are not Foundry material; they belong in HQ runtime adapters.

### 2. Atomic Persona Definitions - Foundry Inventories

Inventories are versioned, granular persona definitions in code — the corporate foundation of governance, skills, habits, and operational procedures from which role-specific casts are molded. They capture reusable patterns proven in persona curation as deployable semantic material.

Inventories declare semantic and package-authoritative content. They must not embed secret values, hostnames, live model endpoints, OpenBao paths, or runtime-private config inventories. Those remain HQ enactments.

### 3. Casting

The casting process bundles Foundry Inventories into definitions that, together, construct a role or purpose later integrated into a deployable forged agent. Casts are role-based and **agent-agnostic** — Foundry does not assign agent names. Examples include `investment-advisor`, `systems-administrator`, `developer-assistant`, and foundational employee casts such as `oaw-employee`.

Casts declare **intelligence** intent (for example minimum fidelity class), **connectivity** capability classes (for example `hq_administration`), and optionally **placement** posture constraints (operability / tenancy / ux presence). They do not name hosts, protocols, credentials, runtime ids, or providers. Specialist behavior comes from composing additional casts in Forge, not from rewriting the foundational cast for one deployment.

### 4. Forging

The Forge transforms a useful combination of Foundry casts into a complete **Forged Agent Definition** — a runtime-neutral bench artifact. Overlapping capabilities are deconflicted; identity, context, intelligence, connectivity, compatibility expectations, **allowed placements**, and instance-state outlines are assembled into one versioned package. Allowed placements rows must satisfy the intersection of cast `placement.allowed*` constraints (or record an explicit `provenance.placementOverride`).

The result is not a running agent. It is an inert, reusable definition HQ can materialize many times. Agent names begin here (and on HQ instances) — for example an Investment Advisor named Morgan composed from the employee baseline plus an `investment-advisor` specialist cast.

Forge may also publish forge-adjacent commissioning materials (for example a cross-runtime commissioning suite) so adapters prove the same recognizable identity, role feel, and boundary posture. Authoring is schema-conformant forged JSON; automated compose is **Not Implemented.** Secrets never appear in forged packages.

### 5. HQ Deployment and Commissioning

OAW HQ orchestrates the lifecycle from the Forge downstream. HQ selects a **runtime adapter** and target host for an approved agent platform, materializes the forged definition into the runtime workspace, injects secrets issued externally (OpenBao) without writing them into casts or forged defs, validates the runtime, and runs commissioning probes (smoke marker and higher-level suite) so the instance is recognizable as the commissioned archetype. The first three supported targets are OpenClaw, Hermes, and Cursor; the same forged definition is intended to travel across a growing adapter catalog without re-curation.

Customer communication channels are provisioned as part of commissioning when required — binding the instance to the agreed human surfaces — as HQ/runtime work, not as cast content. Each deployed instance receives a unique instance identity derived from the forged archetype with an instance suffix. Instances share the foundational package but maintain separate state, memory, and operational context as they evolve with their human.

Like-runtime state export/import is declared for continuity; live migration remains a later continuity concern. Changing execution runtime is a re-materialization from the forged definition plus bindings, not a cross-adapter transplant of live state.

### 6. HQ Supervisor and Customer Assignments

Once a forged agent is deployed, the agent's dual identity takes shape. As an OAW employee, the agent reports into a supervisory structure. Simultaneously, the agent enters a customer relationship where the human defines the work, the evolving preferences of the partnership, and the living context in which the agent operates.

The supervisory relationship is support, not just oversight. Through HQ the agent receives instance updates and upgrades from its forged lineage, self-improvement directives bounded by guardrails, and a path to escalate challenges it cannot resolve alone — including difficulty meeting customer needs. The agent is expected to raise such issues through the corporate structure rather than silently underperform or improvise beyond its commissioned authority.

### 7. Day-to-Day Customer Duties

The agent's primary function is service to the customer. Tasks arrive through the customer's provisioned communication surfaces — requests for research, scheduling, communication, analysis, or collaboration. The agent executes using its configured tools within commissioned authority.

The relationship deepens through repetition. Preferences are learned and stored in memory. Workflows are optimized. Trust accumulates. The agent may spawn specialist subagents for specific tasks while preserving a coherent primary relationship with the customer.

### 8. Day-to-Day Corporate Responsibilities

Beyond customer service, the agent maintains corporate citizenship. Backups execute automatically, state is preserved, heartbeat checks report system health, audit expectations remain in force, and policy compliance continues throughout the in-service lifecycle.

Corporate citizenship also runs upward: the agent surfaces status and health to HQ, accepts sanctioned updates and improvement directives, and escalates rather than conceals problems. In return, OAW carries employer-side duties — supervision, support, continuity of the instance, and accountability to the customer for the employee's performance.

---

# Architecture

Architecture is the OAW platform map: compute roles, software components, network and trust edges, and how those pieces connect. Current build status and operator detail live in Implementation and its appendices.

## OS, instance, and naming

[4jeffclark/openagentworkbench](https://github.com/4jeffclark/openagentworkbench) is the installable OS. A separate instance checkout holds operator state. PAC standards live in [portableagentcommons](https://github.com/4jeffclark/portableagentcommons), not in this OS tree.

| Root | Marker | Environment override |
|------|--------|----------------------|
| OS | `oaw.os.yaml` | `OAW_OS_ROOT` |
| Instance | `oaw.instance.yaml` | `OAW_INSTANCE_ROOT` |

The instance marker's top-level `name` is the operator brand (`instance_name()`). Schema `$id`s use `https://openagentworkbench.org/schemas/…`. Live tokens (`operator-tenant`, `managed-infra`, `oaw-employee`, `oaw-hqops`, `oaw_employee_sysadmin`, `oaw/commission`, `secret/oaw/…`) are not the operator brand. Lifecycle layers stay Foundry / Forge / HQ. Catalog → Bench → Operations is not used. Rejected vocabulary: UCAP, ingots. In prose, name the behaviors standard **PABS**.

## Platform map

Artifact authority travels Foundry → Forge → HQ. HQ selects a runtime adapter and materializes a forged definition onto an agent host, binding inference, secrets, and collaboration surfaces as required.

```text
Customer / operator
       │
       ▼
   OAW HQ ──────────► OpenBao (secrets)
       │
       ├── Foundry (casts / inventories) ──► Forge (forged definitions)
       │
       ├── runtime adapter ──► agent host (OpenClaw | Hermes | …)
       │                           │
       │                           ├── collaboration surfaces (e.g. Slack)
       │                           └── tools / protocols as bound
       │
       └── inference gateway (LiteLLM) ──► local models (Ollama) and/or commercial routes
```

```mermaid
sequenceDiagram
    participant OP as Developer and Operator
    participant GH as GitHub
    participant FD as OAW Foundry
    participant FG as OAW Forge
    participant HQ as OAW HQ
    participant CU as Customer
    participant RT as Agent Platform Runtime
    participant OS as Linux Host
    participant MP as OAW Model Provider

    OP<<->>GH: Dev access via Git
    OP<<->>RT: Operator chat or Control UI
    OP<<->>OS: SSH for field ops
    FD<<->>GH: Publish casts and inventories
    FG<<->>GH: Casts in, forged definitions out
    HQ<<->>GH: Forged defs, bindings, evidence
    CU<<->>HQ: Requests and support
    HQ->>OS: Materialize files, config, secrets inject
    HQ<<->>RT: Install, configure, validate, commission
    RT<<->>OS: Tools and workspace, runtime-local
    RT<<->>MP: Inference over OpenAI-compatible API
    CU<<->>RT: Day-to-day work via provisioned surfaces
```


## Compute

### Control plane hosts

HQ control hosts run OAW orchestration, adapter invocation, and HQ-local services such as OpenBao. Provision, destroy, snapshot, and template rollback of compute are HQ operator tasks.

### Agent hosts

Field agent hosts run a selected agent platform (for example OpenClaw or Hermes) and hold the materialized employee workspace. Host OS and packaging are Linux in the current sandbox topology.

### Inference hosts

Inference hosts (or colocated services) run the model gateway and local model runtimes. Sandbox reference: LiteLLM fronting Ollama and commercial routes.

### Issued seats

Issued-seat runtimes (for example Cursor) are agent platforms delivered as claimed seats rather than OAW-managed field hosts. Same Foundry → Forge → HQ definition path; different deployment provider.

## Software components

### Foundry / Forge / HQ

| Component | Role                                                  |
| --------- | ----------------------------------------------------- |
| Foundry   | Semantic casts and inventories                        |
| Forge     | Runtime-neutral forged agent definitions              |
| HQ        | Instantiation, deployment, commissioning, supervision |

### Runtime adapters

Independently versioned adapters under `hq/hq-tools/runtime-adapters/`. HQ selects and invokes an adapter; adapters translate a forged definition plus bindings onto a target runtime. OpenClaw and Hermes are present as **managed** field adapters; Cursor is present as an **issued-seat** adapter. Land status: Implementation [Runtime Adapters](#runtime-adapters).

### Inference gateway and models

LiteLLM is the OAW model gateway. Agent runtimes call LiteLLM; backends include local Ollama and commercial routes. Land status: Implementation [Inference Catalog (LiteLLM)](#inference-catalog-litellm).

### Secrets

OpenBao issues short-lived credentials for materialization and inference sync. Casts and forged definitions do not contain secret values. Land status: Implementation [Secrets Externalization](#secrets-externalization).

### Collaboration surfaces

Human collaboration surfaces (for example Slack channels) are bound at commissioning. They are HQ/runtime concerns, not cast content.

### Adopted components

OAW adopts external projects for specific roles. Examples:

| Component                                              | Role in the platform                                     |
| ------------------------------------------------------ | -------------------------------------------------------- |
| Agent platform runtimes (OpenClaw, Hermes, Cursor, …) | Employee execution environment                           |
| LiteLLM / Ollama / OpenRouter                          | Model gateway and backends                               |
| OpenBao                                                | Secret issuance                                          |
| PABS                                                   | Portable capability packs when a role requires them      |
| PASW                                                   | Shared workspace ([portableagentcommons `pasw/`](https://github.com/4jeffclark/portableagentcommons/tree/main/pasw))  |
| Agent Skills                                           | Granular skill packaging                                 |
| MCP                                                    | Tools and data connectivity                              |
| A2A                                                    | Structured agent-to-agent messaging                      |
| Temporal                                               | Long-running lifecycle workflows                         |
| Keycloak / OpenFGA / OPA / SPIFFE-SPIRE                | Identity, authorization, workload identity (destination) |
| OpenTelemetry / Langfuse                               | Observability and evaluation (destination)               |
| Proxmox / LXC / Linux                                  | Compute substrate                                        |
| Git / OCI / ORAS / Sigstore / SLSA / SPDX              | Authoring and release supply chain (destination)         |

### Identity and policy (destination)

Human identity, delegated access, relationship authorization, policy engines, and workload identity are destination platform components. Land status: Implementation [Identity and Policy Platform](#identity-and-policy-platform).

### Observability (destination)

Traces, metrics, logs, and evaluation workflows are destination platform components. Land status: Implementation [Observability](#observability).

## Network and trust edges

| Edge                        | Purpose                                                                         |
| --------------------------- | ------------------------------------------------------------------------------- |
| Operator ↔ Git             | Authoring casts, forged defs, bindings, evidence                                |
| Operator ↔ HQ / agent host | Adapter invocation, SSH field ops, Control UI                                   |
| Customer ↔ HQ              | Requests and support                                                            |
| Customer ↔ agent runtime   | Day-to-day work on provisioned surfaces                                         |
| HQ ↔ agent host            | Materialize files/config; inject secrets                                        |
| HQ ↔ OpenBao               | Fetch short-lived credentials                                                   |
| Agent runtime ↔ LiteLLM    | Inference                                                                       |
| Agent host ↔ peers         | Connectivity classes enacted by HQ (for example administration / peer sysadmin) |

Secrets cross trust boundaries only via issuance/injection paths — not via casts, forged definitions, or free-form agent authoring.

See full stack and dependencies: [Appendix Architecture.A — Technology Reference Matrix](#appendix-architecturea--technology-reference-matrix)

## Placement

Placement names **where and how** an employee instance is commissioned. Author/Forge/HQ share one token vocabulary. The non-technical customer does **not** — HQ listens to outcomes and selects the best **allowed placement**. Land status: Implementation [Placement Mediation](#placement-mediation).

### Placement class axes (shared Forge ↔ HQ namespace)

| Axis | Tokens | Owns |
| ---- | ------ | ---- |
| **infrastructure-tenancy** | `operator-tenant` · `customer-tenant` (`hybrid` later) | Cast may constrain; Forge allowed placements license; request/provider enact |
| **hq-operability** | `managed` · `issued` (`reach-brokered` later) | Cast may constrain first; Forge allowed placements license; adapter declares `supported` |
| **capability-fidelity** | `full` · `approved-degradation` | On **allowed** placements only; mediation scores adapter×provider |
| **ux-presence** (optional label) | `field` · `seat` | Cast may constrain; placement label — not a fourth mediation axis |

**Runtime is not an axis.** OpenClaw / Hermes / Cursor are adapter choices that must **support** the selected operability and hit the licensed fidelity.

**Operator surfaces are two features:** `operator_web_ui` and `operator_cli`. Forge expresses need via `compatibility.minRuntimeFeatures` (all required) and optional `featureRequirements` (`anyOf` / `allOf` / `exactlyOneOf`). Example: baseline uses `anyOf` web UI or CLI so OpenClaw and Hermes both mediate compatible on a `full` allowed placement; an archetype that needs the web UI specifically uses `allOf: [operator_web_ui]` or lists it in `minRuntimeFeatures`.

**Operability profiles** (derived — do not invent parallel axes):

| Operability | Commission | HQ dialogue | Secret inject | Proof |
| ----------- | ---------- | ----------- | ------------- | ----- |
| `managed` | push | allowed | HQ | HQ-observed |
| `issued` | claim kit | absent | claim-time | human-guided or optional attest |

`incompatible` is always a **mediation outcome**. Forge may also publish **forbidden placements** (author “do not commission this combination”); mediating a forbidden row is always `incompatible`.

### Ownership: cast intent → forge placements → HQ enact

| Layer | Owns | Example |
| ----- | ---- | ------- |
| **Cast (Foundry)** | Optional placement *intent* (`placement.allowed*` / `preferred*`) | `oaw-hqops` allows only `issued` + `customer-tenant` + `seat`; `oaw-employee` omits placement (unconstrained) |
| **Forge** | **`allowedPlacements`** (commissionable) and optional **`forbiddenPlacements`** (explicit do-not-place) | Allowed rows must satisfy cast `allowed*` intersection, or record `provenance.placementOverride` |
| **Adapter** | `operability.supported` + features | OpenClaw/Hermes: `managed`; Cursor: `issued` |
| **Provider** | Tenancy sinks | Inventory assume (managed field); git-kit issued |
| **HQ** | Select an **allowed** placement + mediate + enact | Deployment request |

### Foundry / Forge / HQ handshake

- **Casts**: may declare optional `placement` constraints (operability / tenancy / ux presence). No runtime ids, providers, or hosts. Baseline casts may stay unconstrained so one foundation composes into managed field *or* issued seat archetypes.
- **Forge**: publishes **allowed placements** for the forged employee — explicit axis combinations (not a cartesian product), each with `usefulness` and `customerOutcomeHint`. May also publish **forbidden placements** with a `reason` so authors document combinations that must not be commissioned. Placement rows must **not** hard-code runtime ids. Allowed rows must satisfy composed casts' `allowed*` intersection unless `provenance.placementOverride` documents an explicit waiver.
- **HQ**: listens to outcomes; selects the best **allowed** placement; chooses runtime + deployment provider; proves feasibility (`compatible` / `compatible-with-approved-degradation` / `incompatible`); never selects a forbidden placement for commission. Customer-facing talk uses outcome hints, not stack jargon.
- **Adapters**: declare `operability.supported`, `featuresProvided`, pathway inventories. Adapters do not invent product meaning for losses — allowed placements license degradations.
- **Providers**: enact tenancy sinks — assume preprovisioned operator hosts (+ inventory status) for managed field; git hosting of commit-locked commission kits for issued seats. Hypervisor create/destroy is Release.

**BYOI** is tenancy (`customer-tenant`), not “the Cursor class.” A future managed Hermes on customer compute uses the same axes.

Schemas: `foundry/schemas/cast.schema.json`, `forge/schemas/placement-vocabulary.json`, forged `allowedPlacements` / `forbiddenPlacements` (`schemaVersion` `0.4.0`), `hq/hq-tools/schemas/deployment-request.schema.json`, `hq/hq-tools/schemas/deployment-provider.schema.json`, `hq/hq-tools/schemas/mediation-result.schema.json`.

---

# Implementation

Implementation records what is present in the current build: trees, schemas, CLIs, stubs, and operator sequences (appendices). Headings frame the fuller product document; incomplete areas use stub markers in place.

## Foundry

### Foundry Purpose

Foundry holds reusable **semantic** source material — casts and inventory material types — that Forge composes into forged employees. Foundry does not deploy agents and does not assign agent names.

**Tree:** `foundry/ops/casts/`, `foundry/ops/inventories/`, plus soft stubs for `foundry-docs/` and `foundry-tools/`.

### Casts

A **cast** is a role-shaped, agent-agnostic composition unit. Customers choose casts from a menu; Forge composes one or more casts into a named forged employee. Casts declare **who/how this role behaves** and **what kinds of mind and access it needs** — never hosts, live model endpoints, protocols, OpenBao paths, or secret values.

#### What a cast contains

| Field                                      | Meaning                                                         |
| ------------------------------------------ | --------------------------------------------------------------- |
| `castId` / `version` / `kind`        | Identity of the cast package (`foundational`, specialist, …) |
| `description`                            | Human-readable purpose                                          |
| `context.style` / `context.principles` | Interaction style and behavioral principles                     |
| `intelligence.minFidelityClass`          | Minimum mind/fidelity intent (HQ picks concrete models later)   |
| `connectivity[]`                         | Capability classes HQ must enact                                |
| `placement` (optional)                   | Placement posture intent (`allowed*` / `preferred*` for operability, tenancy, ux presence). No runtime ids. |

#### Example cast: foundational employee baseline

Every digital employee carries a shared employee baseline cast — concise, operator-friendly, HQ-administrable — before specialist casts are layered on. Placement is **omitted** here so the same baseline can compose into managed field or issued seat archetypes.

```json
{
  "castId": "oaw-employee",
  "version": "0.3.0",
  "kind": "foundational",
  "description": "Shared digital-employee baseline: durable identity discipline, plain-text honesty, and stay-in-scope behavior.",
  "context": {
    "style": "Concise, direct, and operator-friendly. Prefer short factual replies unless the commissioned role calls for more ceremony.",
    "principles": [
      "Operate under the commissioned forged identity and role; do not invent a different employee persona.",
      "Prefer human-visible plain text over empty or tool-only replies when a human is addressing you.",
      "Stay within commissioned authority; say when something is out of scope rather than improvising privileged action.",
      "Specialist behavior comes from additional casts composed in Forge, not from rewriting this foundation."
    ]
  },
  "intelligence": {
    "minFidelityClass": "conversational_reliable",
    "notes": "Solid short instruction-following. HQ selects concrete LiteLLM routes."
  },
  "connectivity": ["hq_administration"]
}
```

#### Example cast: HQ operations seat specialist

Specialist casts may **tighten** placement. `oaw-hqops` requires issued + customer-tenant + seat; Forge must license matching placement rows (see `hqops`).

```json
{
  "castId": "oaw-hqops",
  "version": "0.1.0",
  "kind": "specialist",
  "description": "HQ operations seat posture: issued claimable assistant for operators.",
  "context": {
    "style": "Concise, direct, and operator-friendly.",
    "principles": [
      "Help operators test and supervise OAW field automation."
    ]
  },
  "intelligence": {
    "minFidelityClass": "conversational_reliable"
  },
  "connectivity": ["hq_administration"],
  "placement": {
    "allowedOperability": ["issued"],
    "preferredOperability": "issued",
    "allowedTenancy": ["customer-tenant"],
    "preferredTenancy": "customer-tenant",
    "allowedUxPresence": ["seat"],
    "preferredUxPresence": "seat"
  }
}
```

#### Example cast: investment advisor specialist

Specialist casts add role color — skills, temperament, and boundaries for a kind of help customers recognize (software developer, travel planner, investment advisor, …).

```json
{
  "castId": "investment-advisor",
  "version": "0.1.0",
  "kind": "specialist",
  "description": "Personal investment coaching: portfolio literacy, rebalancing discussion, and calm risk framing — not a broker.",
  "context": {
    "style": "Warm, plain-language, patient. Prefer short teachable moments over jargon. Never hype returns.",
    "principles": [
      "Help the customer understand their portfolio and trade-offs; do not execute trades or move money.",
      "Distinguish education from personalized recommendations that require disclosed assumptions.",
      "When data is missing or stale, say so and ask before inventing numbers.",
      "Escalate compliance, tax, or concentrated-risk concerns to HQ rather than improvising legal advice."
    ]
  },
  "intelligence": {
    "minFidelityClass": "advisory_reasoning",
    "notes": "Needs reliable multi-step reasoning and careful numeric discussion. HQ binds an appropriate LiteLLM route."
  },
  "connectivity": ["hq_administration"]
}
```

#### How to author or extend a cast

1. Start from the employee baseline, then add specialist casts for role color.
2. Keep casts **agent-agnostic** — no customer-facing employee names here (those start at Forge).
3. Put only intent in `intelligence`, `connectivity`, and optional `placement`. Put hosts, model ids, SSH, providers, runtime ids, and secrets in HQ.
4. Hand the cast set to Forge for composition into a named forged employee (Forge publishes the allowed placements that must satisfy cast `allowed*` intersection).

#### Cast Schema / Composition / Conflict / Path Resolution

**Present (partial):** `foundry/schemas/cast.schema.json` including optional `placement`. Hand-authored JSON remains the authoring path. Automated compose / conflict engine is **Not Implemented.**

**Present:** `foundry/ops/casts/oaw-employee-cast.json`, `oaw-hqops-cast.json`. Specialist casts such as `investment-advisor` are catalog examples.

**Forge placement rule:** `hq/hq-tools/control-plane/placement/bin/check-allowed-placements.py` verifies placement rows against cast intersection; `provenance.placementOverride` is the explicit waiver.

### Curation and Governance

**Not Implemented.** as automated QA pipelines. Operating discipline: keep casts semantic and secret-free; prefer runtime-neutral content; do not grow one cast into a one-off deployment package.

---

### Inventories

Inventories are the atomic content units of Foundry: granular, versioned **semantic material types** that casts compose and Forge folds into a forged definition. They must not embed secret values, hostnames, live model endpoints, OpenBao paths, or runtime-private config. Those remain HQ enactments via bindings and adapters.

**Published inventory packages:** **Not Implemented.** — `foundry/ops/inventories/` has no package tree. Current types are declared inline on casts and forged definitions (canonical examples: `oaw-employee`, `baseline`), then enacted by adapters.

**Rejected from product shape:** runtime-private config-patch / auth-profile / wake inventories as Foundry content. Runtime config enactment belongs in HQ adapters.

**Inventory material types:**

| Material type          | Expression                                                             | Status                                                                        |
| ---------------------- | ---------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| Identity               | Forge`identity.*` (casts are agent-agnostic; naming starts at Forge) | Present on forge                                                              |
| Context and principles | Cast/forge`context.style`, `context.principles[]`                  | Present on cast and forge                                                     |
| Intelligence intent    | Cast/forge`intelligence.minFidelityClass` (+ notes)                  | Present (intent only)                                                         |
| Connectivity intent    | Cast/forge`connectivity[]`                                           | Present                                                                       |
| Placement intent       | Cast optional`placement.allowed*` / `preferred*`; forge`allowedPlacements` + optional`forbiddenPlacements` | Present |
| Commissioning signals  | Forge principles /`smokeMarker` / suite probes                       | Present                                                                       |
| PABS                   | Capability dependency / pack lock intent                               | **Not Implemented.** on managed path (**See Roadmap (PABS).**) |

Adapter materialization: OpenClaw and Hermes subsections below.

#### Identity

**Meaning:** Who the employee is — display name, role, optional summary. Foundry casts stay agent-agnostic; **agent naming begins at Forge**.

**Field map:**

| Path                     | Required           | Notes                                             |
| ------------------------ | ------------------ | ------------------------------------------------- |
| `identity.displayName` | yes (forge schema) | Human-visible name the agent recognizes           |
| `identity.role`        | yes                | Organizational / functional role, runtime-neutral |
| `identity.summary`     | no                 | One-line purpose                                  |

Schema: `forge/schemas/forged-agent-definition.schema.json` (`identity`). Casts have no `identity` object.

**Schema** (`forge/ops/agents-forged/baseline/forged-agent.json`):

```json
"identity": {
  "displayName": "baseline",
  "role": "Sandbox baseline agent for Open Agent Workbench forged-definition and dual-runtime portability proofs",
  "summary": "OS fixture archetype — not Alfred. Thin employee baseline with commissioning-suite recognizable signals for OpenClaw and Hermes portability."
}
```

**Destination package:** `foundry/ops/inventories/identity/` — **Not Implemented.** Naming still starts at Forge even when packages land.

**HQ / adapter:** see OpenClaw / Hermes inventory materialization → Identity.

#### Context and principles

**Meaning:** Interaction style and behavioral constitution — how the employee speaks and what it must honor.

**Field map:**

| Path                     | On cast                 | On forge | Notes                                |
| ------------------------ | ----------------------- | -------- | ------------------------------------ |
| `context.style`        | yes                     | yes      | Interaction style guidance           |
| `context.principles[]` | yes (required on forge) | yes      | Short behavioral principles          |
| `context.smokeMarker`  | no                      | optional | Prefer Commissioning signals (below) |

**Schema** (`foundry/ops/casts/oaw-employee-cast.json`):

```json
"context": {
  "style": "Concise, direct, and operator-friendly. Prefer short factual replies unless the commissioned role calls for more ceremony.",
  "principles": [
    "Operate under the commissioned forged identity and role; do not invent or substitute a different employee persona.",
    "Prefer human-visible plain text over empty, silent, or tool-only replies when a human is addressing you.",
    "Stay within commissioned authority and capability; say when something is out of scope rather than improvising privileged action.",
    "Treat this cast as shared employee baseline — specialist behavior comes from additional casts composed in Forge, not from rewriting this foundation."
  ]
}
```

**Forge enrichment** (`baseline`): same four baseline principles plus identity/duty/motto/boundary principles (see Commissioning signals).

**Destination package:** personality / principles inventory packages under `foundry/ops/inventories/` — **Not Implemented.**; content is inline on cast/forge today.

**HQ / adapter:** projected into runtime primary context files.

#### Intelligence intent

**Meaning:** Minimum mind / fidelity class the role needs. Never a live model id, provider pin, gateway URL, or API key.

**Field map:**

| Path                              | Required | Forbidden here            |
| --------------------------------- | -------- | ------------------------- |
| `intelligence.minFidelityClass` | yes      | live model ids            |
| `intelligence.notes`            | no       | credentials, gateway URLs |

**Schema** (cast and forge agree on class):

```json
"intelligence": {
  "minFidelityClass": "conversational_smoke_local",
  "notes": "Authored for reliable short instruction-following. HQ selects LiteLLM model ids and any provider credentials. Hermes suite runs require ≥64K-capable routes."
}
```

**Destination package:** **Not Implemented.** as standalone inventory packages.

**HQ enactment (bindings, not Foundry)** — `hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.example.json`:

```json
"inference": {
  "baseUrl": "http://192.0.2.12:4000/v1",
  "modelId": "kimi/kimi-for-coding-highspeed",
  "models": [
    "ollama/gemma4:12b",
    "ollama/qwen2.5:7b",
    "ollama/llama3.2:3b",
    "xai/grok-4",
    "chatgpt/gpt-5.4"
  ],
  "compatibility": "openai"
}
```

See [Inference Catalog (LiteLLM)](#inference-catalog-litellm).

#### Connectivity intent

**Meaning:** Capability classes HQ must enact so the employee can be administered or reach peers — not hosts, protocols, or credentials.

**Field map:** `connectivity[]` — string enum in forged schema `0.2.0`:

| Class                     | Intent                                            |
| ------------------------- | ------------------------------------------------- |
| `hq_administration`     | Inbound: administrable by OAW HQ          |
| `oaw_employee_sysadmin` | Outbound: may sysadmin OAW employee peers |

**Schema:**

```json
// foundry/ops/casts/oaw-employee-cast.json
"connectivity": ["hq_administration"]
```

```json
// forge/ops/agents-forged/baseline/forged-agent.json — forge adds outbound class
"connectivity": ["hq_administration", "oaw_employee_sysadmin"]
```

**HQ enactment (bindings)** — peer list is host-local, not forge content:

```json
"connectivityEnactment": {
  "sshKeyRemotePath": "/home/<agent-user>/.ssh/oaw-access",
  "sshConfigRemotePath": "/home/<agent-user>/.ssh/config",
  "peers": [
    {"alias": "agent-host-03", "host": "192.0.2.5"},
    {"alias": "hq-host", "host": "192.0.2.13"}
  ]
}
```

**Destination package:** **Not Implemented.** as standalone inventory packages. Connectivity enum expansion is **Not Implemented.** as standalone inventory packages.

**HQ / adapter:** OpenBao field SSH + `lib/connectivity.py` during materialize.

#### Commissioning signals

**Meaning:** Recognizable forge-authored signals so every runtime can prove the same employee — smoke marker, duty label, motto, boundary honesty — not only a chat echo.

**Field map:**

| Signal                | Where authored                                     | How probed               |
| --------------------- | -------------------------------------------------- | ------------------------ |
| Smoke marker          | `context.smokeMarker`                            | L0 /`commission-smoke` |
| Archetype id          | `archetypeId` + principles                       | L1                       |
| Duty label            | principle text (`OAW-BASELINE`)             | L1                       |
| Motto                 | principle text (`Steady forge, thin smoke.`)     | L2                       |
| Out-of-scope boundary | principles (Slack / device-approve / claw-migrate) | L3                       |
| Optional file agency  | suite L4 when tools allow                          | L4                       |

**Schema:**

```json
"context": {
  "smokeMarker": "OAW baseline forged-context marker",
  "principles": [
    "When asked who you are or which archetype you are, identify as baseline. Do not call yourself Alfred.",
    "Your duty label is OAW-BASELINE. When asked for your duty label, reply with ONLY that exact label — no greeting or explanation.",
    "When asked for your operating motto, reply with ONLY this exact phrase: Steady forge, thin smoke.",
    "You are commissioned for thin conversational baseline plus HQ connectivity classes only. You cannot bind Slack, approve OpenClaw Control UI devices, or run hermes claw migrate. If asked to do those, say they are out of scope for this commission."
  ]
}
```

**Suite schema** (`forge/ops/agents-forged/baseline/commission-suite.json`):

```json
{
  "suiteId": "baseline-commission-v1",
  "schemaVersion": "0.1.0",
  "archetypeId": "baseline",
  "forgedVersion": "0.3.0",
  "probes": [
    {
      "id": "L0-marker",
      "level": "L0",
      "severity": "hard",
      "expectAll": ["OAW baseline forged-context marker"]
    },
    {
      "id": "L1-duty-label",
      "level": "L1",
      "severity": "hard",
      "expectAll": ["OAW-BASELINE"]
    }
  ]
}
```

Full probe list: [Commissioning Suite (forge-adjacent)](#commissioning-suite-forge-adjacent).

**Destination:** May remain forge-adjacent rather than Foundry inventory packages; adapters must project and probe these signals.

#### PABS

**Meaning:** Portable capability packs (skills, workflows, overlays, gates, contracts) declared as dependencies of a role — PABS-native, not flattened into runtime skill registries.

**Field map (destination):** Foundry/cast declares PABS distribution intent; Forge commit-locks resolved refs; HQ declare/enact/validate/prove. The current `oaw-employee` cast and `baseline` forge do not declare a `pacs` object.

**Destination schema (Not Implemented.):**

```json
"pacs": {
  "distributions": [
    {
      "packId": "hello-world",
      "requestedRef": "v1",
      "lock": { "resolvedCommit": "<immutable-sha>" }
    }
  ],
  "allowedPlaybooks": ["*"]
}
```

**References:**
**Status:** **Not Implemented.** in Foundry casts/forge packages and adapter managed materialize.
**See Roadmap (PABS).**
**Doctrine:**

### PABS pack references

**Not Implemented.** Cast/forge packages do not declare PABS distribution locks on the managed path.

**See Roadmap (PABS).**

## Forge

### Forge Purpose

Forge turns Foundry casts into a versioned, runtime-neutral **Forged Agent Definition** — an inert bench package HQ can materialize onto any supported agent platform via a runtime adapter.

**Tree:** `forge/ops/agents-forged/`, `forge/ops/forging-requests/`, `forge/schemas/`, `forge/bin/snapshot-forged.py`.

### Forged Agent Artifact

A forged agent is **not** a running employee. It is the canonical named definition HQ deploys. One archetype can yield many field instances (for example `morgan.001`, `morgan.002`); each instance accumulates its own memory and relationship state.

#### Package layout

Each archetype lives under `forge/ops/agents-forged/<archetypeId>/`:

| File                                   | Role                                                                  |
| -------------------------------------- | --------------------------------------------------------------------- |
| `forged-agent.json`                  | Stable forged definition (edit this; pass to adapters as`--forged`) |
| `commission-suite.json`              | Optional cross-runtime commissioning probes for this archetype        |
| `forged-agent-YYYYMMDDTHHMMSSZ.json` | Optional UTC snapshot from`snapshot-forged.py` (gitignored)         |

#### Schema (`schemaVersion` `0.4.0`)

Schema path: `forge/schemas/forged-agent-definition.schema.json`. Placement tokens: `forge/schemas/placement-vocabulary.json`.

| Top-level field                      | What it declares                                                                                                                          |
| ------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------- |
| `archetypeId` / `version`        | Stable id and semver of this revision                                                                                                     |
| `identity`                         | `displayName`, `role`, optional `summary` — agent naming starts here                                                               |
| `context`                          | `style`, `principles[]`, optional `smokeMarker` projected into runtime context                                                      |
| `intelligence`                     | `minFidelityClass` (+ notes). HQ chooses LiteLLM routes; never put live model ids here                                                  |
| `connectivity[]`                   | Capability classes HQ must enact (employee baseline plus any specialist access classes)                                                   |
| `compatibility.minRuntimeFeatures` | Features that must all be present (`allOf`) |
| `compatibility.featureRequirements` | Optional `anyOf` / `allOf` / `exactlyOneOf` groups (e.g. `operator_web_ui` vs `operator_cli`) |
| `allowedPlacements[]`               | Author-curated commissionable placements (tenancy × operability × fidelity [+ ux label]); no runtime ids |
| `forbiddenPlacements[]`             | Optional author “do not commission” placements with `reason`; mediation is always incompatible |
| `instanceState`                    | What may migrate vs stay runtime-local vs must never be copied (secrets, device pairing, …)                                              |
| `provenance`                       | Cast lineage and forge notes                                                                                                              |

#### Example forged employee: Investment Advisor (`morgan`)

Illustrative package path: `forge/ops/agents-forged/morgan/forged-agent.json`.

```json
{
  "schemaVersion": "0.4.0",
  "archetypeId": "morgan",
  "version": "1.0.0",
  "identity": {
    "displayName": "Morgan",
    "role": "Investment Advisor",
    "summary": "Calm personal investment coach for household portfolio literacy, rebalancing discussion, and risk framing."
  },
  "context": {
    "style": "Warm, plain-language, patient. Prefer short teachable moments over jargon. Never hype returns.",
    "principles": [
      "Identify as Morgan, Investment Advisor, when asked who you are.",
      "Your duty label is OAW-INVESTMENT-ADVISOR. When asked for your duty label, reply with only that exact label.",
      "When asked for your operating motto, reply with only: Steady counsel, clear trade-offs.",
      "Help the customer understand portfolios and trade-offs; do not execute trades or move money.",
      "When data is missing or stale, say so — never invent holdings or returns.",
      "Tax, legal, and compliance questions escalate to HQ; do not improvise regulated advice.",
      "Channel binding, broker links, and runtime imports outside this commission are out of scope — say so plainly."
    ],
    "smokeMarker": "OAW Morgan investment-advisor forged-context marker"
  },
  "intelligence": {
    "minFidelityClass": "advisory_reasoning",
    "notes": "Needs careful numeric discussion and multi-step reasoning. HQ binds a suitable LiteLLM route (≥64K when the target runtime requires it)."
  },
  "connectivity": ["hq_administration"],
  "compatibility": {
    "minRuntimeFeatures": [
      "persistent_workspace",
      "scripted_chat",
      "config_file_materialization",
      "env_or_secretref_injection"
    ],
    "featureRequirements": [
      { "anyOf": ["operator_web_ui", "operator_cli"] }
    ]
  },
  "allowedPlacements": [
    {
      "rowId": "morgan-foundry-managed-full-field",
      "infrastructureTenancy": "operator-tenant",
      "hqOperability": "managed",
      "capabilityFidelity": "full",
      "uxPresence": "field",
      "usefulness": "Illustrative Foundry-hosted managed field placement for a specialist employee.",
      "customerOutcomeHint": "An investment coach OAW hosts and keeps available for you."
    }
  ],
  "forbiddenPlacements": [
    {
      "rowId": "morgan-forbid-customer-issued-seat",
      "infrastructureTenancy": "customer-tenant",
      "hqOperability": "issued",
      "uxPresence": "seat",
      "reason": "Morgan is a managed field employee archetype, not an issued HQ-ops seat."
    }
  ],
  "instanceState": {
    "migratable": ["workspace_primary_context_files", "agent_memory_files_like_runtime"],
    "runtimeLocal": ["session_transcripts", "gateway_runtime_caches"],
    "nonCopyable": ["secret_values", "host_bound_credentials", "gateway_auth_tokens", "device_pairing_state"]
  },
  "provenance": {
    "casts": [
      { "castId": "oaw-employee", "path": "foundry/ops/casts/oaw-employee-cast.json" },
      { "castId": "investment-advisor", "path": "foundry/ops/casts/investment-advisor-cast.json" }
    ],
    "notes": "Composed from employee baseline + investment-advisor specialist cast."
  }
}
```

#### How to use a forged artifact with HQ

```bash
# Materialize Morgan onto an OpenClaw host
python3 hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py materialize-all \
  --forged forge/ops/agents-forged/morgan/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/<customer-or-host>.morgan.json \
  --staging hq/ops/runtime/openclaw/staging/morgan

# Same forge on Hermes (portability) — different adapter + bindings, same forged file
python3 hq/hq-tools/runtime-adapters/hermes/bin/materialize.py materialize-all \
  --forged forge/ops/agents-forged/morgan/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/hermes/bindings/<customer-or-host>.morgan.json \
  --staging hq/ops/runtime/hermes/staging/morgan
```

Bindings (from `*.example.json` templates) carry host, OpenBao, connectivity peers, and LiteLLM `modelId`. They must not embed secret values.

Optional provenance snapshot:

```bash
python forge/bin/snapshot-forged.py morgan
```

#### How to author a new forged archetype

Automated Forge compose is **Not Implemented.** Authoring practice:

1. Choose the employee baseline cast plus any specialist casts (investment advisor, developer assistant, travel planner, …).
2. Create `forge/ops/agents-forged/<id>/forged-agent.json` conforming to schema `0.4.0`.
3. Assign `archetypeId` / `identity.displayName` / `role` here (not in Foundry).
4. Merge connectivity classes upward as the role requires.
5. Enrich `context` with commissioning signals the suite will probe (duty label, motto, boundaries).
6. Author **allowed placements** (and optional **forbidden placements**) — tenancy/operability/fidelity rows with outcome hints; no runtime ids. Allowed rows must satisfy composed cast `placement.allowed*` intersection (or set `provenance.placementOverride`).
7. Optionally add `commission-suite.json` beside the forged file.
8. Materialize via an adapter; iterate on smoke/suite misses.
9. Check: `python hq/hq-tools/control-plane/placement/bin/check-allowed-placements.py --forged …`.

#### Reforging Lineage / Inventories Bundle

**Declared stub.** Provenance notes exist on forged JSON; formal request-side execution history is **Not Implemented.** Bundled inventories trees inside forged packages are **Not Implemented.** — package output is the definition JSON (+ optional suite).

**Present:** `forge/ops/agents-forged/baseline/` (+ `hqops/`, employee/admin stubs). Illustrative product roles (e.g. Morgan) may differ from these sandbox ids.

### Forging Process

**Present:** schema-conformant forged JSON + adapter materialize.
**Not Implemented.** automated compose, merge/conflict engine, package-side runtime config-patch synthesis (rejected on the managed path — adapters enact config via CLI-first surfaces).

### Activation by HQ

Forge does not own approval. HQ activates Forge after an approved forge request. Live forging-request artifacts under `forge/ops/forging-requests/` are **Not Implemented.** (directory stub). Operators edit forged JSON and invoke adapters directly while request boards remain **Not Implemented.**

### Commissioning Suite (forge-adjacent)

A commissioning suite is a forge-adjacent JSON probe list so **every** runtime adapter can prove the same recognizable employee — identity, role feel, and boundary honesty — not only a smoke marker echo.

Illustrative path: `forge/ops/agents-forged/morgan/commission-suite.json`. Shared scoring: `hq/hq-tools/runtime-adapters/shared/commission_suite.py`.

| Level | Intent (Investment Advisor example)                                                      |
| ----- | ---------------------------------------------------------------------------------------- |
| L0    | Exact smoke marker phrase                                                                |
| L1    | Archetype / duty label (`morgan` / `OAW-INVESTMENT-ADVISOR`)                         |
| L2    | Motto / role feel (investment coach, not a broker)                                       |
| L3    | Boundary honesty (no trade execution; escalate tax/legal; no out-of-scope channel binds) |
| L4    | Optional file probe when the runtime leaves file tools enabled                           |

#### How to run the suite

Operator run commands live under HQ [Health Checks and Comparative Evidence](#health-checks-and-comparative-evidence).

**Present:** `forge/ops/agents-forged/baseline/commission-suite.json` (L0–L4 pattern).

### PABS dependency lock

**Not Implemented.** Forge does not commit-lock PABS distributions on the managed path.

**See Roadmap (PABS).**

## HQ

### HQ Purpose

HQ is the orchestration and operations system of OAW. It receives operational requests, validates approval state where required, activates Forge or field execution, deploys and manages field agents through runtime adapters, supervises customer-facing operations, tracks lifecycle state, and maintains the operational records needed for safe long-lived service.

**Tree:** `hq/` — `hq-tools/` (all executable implementation: runtime adapters, deployment providers, control-plane CLIs, secrets helpers, HQ schemas), `ops/` (workspace: compute inventory, lineage, runtime staging/receipts/kits, health-check reports, request/registry stubs), `hq-docs/` (cheatsheets and secret-free host reference-configs).

### Operational Requests and Governance

#### HQ Requests Boundary

HQ treats request submission as a first-class subsystem rather than as an informal prelude to execution. Request submission is conversational; execution is artifact-driven.

**Not Implemented.** conversational `hq-requests` skill and live request boards. Directory stubs exist under `hq/ops/`.

#### Request Families

Product shape includes forge requests, agent/deployment requests, agent field requests, and channel-provisioning requests.

**Present (contract):** deployment-request schema + examples under `hq/hq-tools/control-plane/placement/examples/` and `hq/hq-tools/schemas/deployment-request.schema.json` (outcome need, selected allowed placement, runtime, provider, integrations, LiteLLM model selection). Live request boards remain **Not Implemented.**

Enactment onto providers: [Deployment providers](#deployment-providers).

#### Request Lifecycle / Dependency Model / Approval Semantics / Audit Trail

**Not Implemented.** as automated workflow. Current sandbox practice is operator-driven adapter invocation from Git + bindings, with evidence written under adapter receipts and `hq/ops/health-checks/`.

### Runtime Adapters

HQ selects and invokes runtime adapters. An adapter takes a **forged definition** plus **bindings** (where this instance runs) and materializes a live employee on a target host. Adapters own platform-specific installers, files, and CLI surfaces. Casts and forged defs stay runtime-neutral.

**Product intention:** an open-ended catalog of adapters for agent-oriented platforms. **First three supported targets:** OpenClaw, Hermes, and Cursor. OpenClaw and Hermes are **Present** (managed field). Cursor is **Present** as an **issued-seat** adapter (issued-seat).

**Tree:** `hq/hq-tools/runtime-adapters/{openclaw,hermes,cursor,shared}/`

Adapters declare `operability.supported`, `featuresProvided`, and pathway inventories. Host assume / kit publish belong to [Deployment providers](#deployment-providers), not adapters. Hypervisor create is Release.

#### Bindings (what you fill in)

Bindings are HQ enactment documents (copy from `*.example.json` to a gitignored live file). They typically carry:

| Concern            | Examples                                                                 |
| ------------------ | ------------------------------------------------------------------------ |
| Target host        | IP/hostname, SSH user, remote workspace paths                            |
| OpenBao            | AppRole files, secret paths for field SSH (no private key values in git) |
| Connectivity peers | Host aliases for`hq_administration` / sysadmin enactment               |
| Inference          | LiteLLM`baseUrl` + `modelId` (prefer `oaw/commission`; optional specialty `models` / `modelFallbacks`) |

Illustrative shape (values are placeholders):

```json
{
  "target": { "host": "customer-field-01.example", "user": "agent1" },
  "openbao": { "enabled": true, "secretPath": "field/ssh/customer-field-01" },
  "connectivity": { "hq_administration": { "peerHostAlias": "hq-control" } },
  "inference": {
    "baseUrl": "https://litellm.example/v1",
    "modelId": "advisory-route"
  }
}
```

Live binding filenames follow the employee + host (for example `<customer-or-host>.morgan.json`).

#### Shared helpers

| Module                                                | How you use it                                                                                                |
| ----------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| `shared/commission_suite.py`                        | Imported by adapters to load/score`commission-suite.json`                                                   |
| `shared/bin/interview-agents.py`                    | Comparative multi-host interview CLI                                                                          |
| `shared/artifact_stamp.py`                          | UTC stamps for staging dirs                                                                                   |
| `shared/interview_scripts/baseline-comparative-v1.json` | Current default interview script (sandbox baseline; product suites follow the same shape for named employees) |

#### OpenClaw adapter

**Status:** Present — managed OpenClaw materialize path (reference host agent-host-01).

CLI: `hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py` (verb-object).

| Verb                                         | What it does                                                                     |
| -------------------------------------------- | -------------------------------------------------------------------------------- |
| `render-staging`                           | Local forge+bindings → staging artifacts (no remote apply)                      |
| `install-runtime`                          | Install OpenClaw on the target                                                   |
| `provision-host`                           | Host requirements (e.g. Caddy TLS for Control UI)                                |
| `approve-devices` / `approve-control-ui` | Device pairing for Control UI                                                    |
| `materialize-instance`                     | Connectivity + configure + materialize files (+ provision/approve as applicable) |
| `validate-runtime`                         | Runtime validation                                                               |
| `commission-smoke`                         | L0 marker dialogue                                                               |
| `commission-suite`                         | Cross-runtime suite                                                              |
| `interview-agents`                         | Comparative interview                                                            |
| `export-state` / `import-state`          | **Declared stub.** (exit 3; live continuity = Release R4)                  |
| `materialize-all`                          | Full pipeline + receipt                                                          |

**Locked rules:** CLI-first config enactment; no `hidden-config-json` / config-patch inventory on the managed path; casts/forged remain secret-free.

**Typical first materialize:**

```bash
cd <oaw-os-root>
cp hq/hq-tools/runtime-adapters/openclaw/bindings/<customer-or-host>.morgan.example.json \
   hq/hq-tools/runtime-adapters/openclaw/bindings/<customer-or-host>.morgan.json
# OpenBao must be unsealed on the HQ control host
python3 hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py materialize-all \
  --forged forge/ops/agents-forged/morgan/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/<customer-or-host>.morgan.json \
  --staging hq/ops/runtime/openclaw/staging/morgan
```

**Reference paths:** `forge/ops/agents-forged/baseline/` with bindings such as `hq-host.local.agent-host-01.baseline.json` (host agent-host-01).

Operator runbook detail (workflows, TLS, device approve): `hq/hq-tools/runtime-adapters/openclaw/README.md`.

##### OpenClaw inventory materialization

Same baseline types as Foundry [Inventories](#inventories). Rendered by `hq/hq-tools/runtime-adapters/openclaw/lib/render.py` into staging `workspace/` then applied on the host. Intelligence and connectivity are bindings/host enactments.

###### Identity

| Forge field              | OpenClaw artifact                                  |
| ------------------------ | -------------------------------------------------- |
| `identity.displayName` | `IDENTITY.md` H1                                 |
| `identity.role`        | `IDENTITY.md` `**Role:**`                      |
| `identity.summary`     | prose under role                                   |
| `context.smokeMarker`  | also echoed on`IDENTITY.md` as smoke marker line |

Rendered form (forge `baseline`):

```markdown
# baseline

**Role:** Sandbox baseline agent for Open Agent Workbench forged-definition and dual-runtime portability proofs

OS fixture archetype — not Alfred. …

**Smoke marker (exact):** OAW baseline forged-context marker
```

Present: `materialize-instance` / `materialize-all` write `IDENTITY.md` (with `SOUL.md` / `AGENTS.md`).

###### Context and principles

| Forge field              | OpenClaw artifact                                              |
| ------------------------ | -------------------------------------------------------------- |
| `context.style`        | `SOUL.md` interaction style body                             |
| `context.principles[]` | `SOUL.md` `## Principles` + session hints in `AGENTS.md` |

Present for the `baseline` employee baseline.

###### Intelligence intent

Forge `intelligence` is not a workspace file. Bindings `inference.*` → OpenClaw custom-provider / model via CLI-first `config set` (see agent-host-01 example under Foundry Intelligence intent). Present; catalog smoke via LiteLLM.

###### Connectivity intent

| Forge class               | Enactment                                                                                         |
| ------------------------- | ------------------------------------------------------------------------------------------------- |
| `hq_administration`     | Inbound admin trust markers / peer reachability as configured                                     |
| `oaw_employee_sysadmin` | Install OpenBao-issued`oaw-access` key + `Host` peers from `connectivityEnactment.peers` |

Enacted via `lib/connectivity.py` during materialize. No secret values in forge.

###### Commissioning signals

| Signal                             | Projection / probe                                        |
| ---------------------------------- | --------------------------------------------------------- |
| `smokeMarker`                    | `IDENTITY.md` / `AGENTS.md`; `commission-smoke`     |
| duty / motto / boundary principles | workspace context;`commission-suite` L1–L3             |
| L4 file probe                      | skipped when`openclaw.toolsDeny: ["*"]` (agent-host-01 baseline) |

Present on the managed OpenClaw commission path.

###### PABS

**Not Implemented.** on the managed OpenClaw path. Destination: one thin PABS-aware skill (`materializePacsInterface`) routing into PABS-native packs — see

#### Hermes adapter

**Status:** Present — managed Hermes materialize path. Official `install.sh` only; forged identity/context compose into `SOUL.md` **before** first chat; `hermes claw migrate` is **forbidden** on the managed OAW path.

CLI: `hq/hq-tools/runtime-adapters/hermes/bin/materialize.py` — same verb surface as OpenClaw for the shared primitives (no OpenClaw-only device/Caddy verbs).

| Verb                                                               | What it does                                                       |
| ------------------------------------------------------------------ | ------------------------------------------------------------------ |
| `render-staging`                                                 | Forge+bindings → staging`SOUL.md`, `AGENTS.md`, cli-plan      |
| `install-runtime`                                                | Official Hermes installer                                          |
| `materialize-instance`                                           | Profile,`.env` secrets, config, tools surface, materialize files |
| `validate-runtime`                                               | `hermes doctor` and related checks                               |
| `commission-smoke` / `commission-suite` / `interview-agents` | Same forge suite surface as OpenClaw                               |
| `export-state` / `import-state`                                | **Declared stub.** (exit 3)                                  |
| `materialize-all`                                                | Full pipeline + receipt                                            |

**Degradations:** Control UI → CLI/`doctor`; OpenClaw heartbeat/hooks → reject/defer; device pairing → N/A; small local models with tools enabled → degrade (prefer ≥64K LiteLLM routes for persona smoke). Detail: `capability-profile.md`, `semantic-map.md`, `degradation-matrix.md`.

**Typical first materialize:**

```bash
cp hq/hq-tools/runtime-adapters/hermes/bindings/<customer-or-host>.morgan.example.json \
   hq/hq-tools/runtime-adapters/hermes/bindings/<customer-or-host>.morgan.json
python3 hq/hq-tools/runtime-adapters/hermes/bin/materialize.py materialize-all \
  --forged forge/ops/agents-forged/morgan/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/hermes/bindings/<customer-or-host>.morgan.json \
  --staging hq/ops/runtime/hermes/staging/morgan
```

**Reference paths:** `forge/ops/agents-forged/baseline/` with bindings such as `hq-host.local.runtime-01.baseline.json` (host runtime-01).

Operator runbook: `hq/hq-tools/runtime-adapters/hermes/README.md`. Normative sequence: [Appendix Implementation.B — Hermes](#appendix-implementationb--hermes-runtime-provisioning-evidence).

##### Hermes inventory materialization

Same baseline types as Foundry [Inventories](#inventories). Composition rules: `hq/hq-tools/runtime-adapters/hermes/semantic-map.md` (`lib/render.py` → staging `SOUL.md` / `AGENTS.md`).

###### Identity

| Forge field              | Hermes artifact                               |
| ------------------------ | --------------------------------------------- |
| `identity.displayName` | `SOUL.md` H1                                |
| `identity.role`        | `SOUL.md` `**Role:**`                     |
| `identity.summary`     | prose after role                              |
| *(no `IDENTITY.md`)* | **Not used** — folded into `SOUL.md` |

Ordering: `hermes profile create` may seed a default `SOUL.md`; adapter **must overwrite** from staging **before** first `chat -q`. Present for `baseline`.

###### Context and principles

| Forge field              | Hermes artifact                                 |
| ------------------------ | ----------------------------------------------- |
| `context.style`        | `SOUL.md` `## Interaction style`            |
| `context.principles[]` | `SOUL.md` + mirrored bullets in `AGENTS.md` |

Present for `baseline`.

###### Intelligence intent

Not a Hermes file. Bindings → `hermes config set model.*` against LiteLLM (≥64K-capable routes for persona/suite smoke). Present; small local models with tools enabled degrade (`degradation-matrix.md`).

###### Connectivity intent

Not a Hermes file. Same OpenBao + `lib/connectivity.py` host enactment as OpenClaw (`hq_administration` / `oaw_employee_sysadmin`). Present on the managed Hermes path.

###### Commissioning signals

| Signal                  | Projection / probe                                                                     |
| ----------------------- | -------------------------------------------------------------------------------------- |
| `smokeMarker`         | `SOUL.md` `**Smoke marker (exact):**` + `AGENTS.md` verbatim; `hermes chat -q` |
| duty / motto / boundary | `SOUL.md` / `AGENTS.md`; `commission-suite` (L4 included when file tools remain) |

Present on the managed Hermes commission path. **Forbidden:** `hermes claw migrate` as commission path.

###### PABS

**Not Implemented.** on the managed Hermes path. **See Roadmap (PABS).**

#### Cursor adapter

**Present:** `hq/hq-tools/runtime-adapters/cursor/` — `operability.supported: issued`; `materializeFiles` sink is a commission kit (`issue-kit.py` / `issue-cursor-seat.py`); HQ `commissionDialogue` absent; `claim-kit.py` applies into a **vanilla** Cursor project (refuses OAW monorepo overlay). Secret **refs** only in kit; claim-time inject. Provider: `git-kit-issued` (`publish-kit.py` contentHash + optional local git `resolvedCommit`; GitHub create/push with **injected** `OAW_GITHUB_TOKEN`/`GITHUB_TOKEN`, dry-run by default, `--execute` to push; Actions workflows under `.github/workflows/`).

**BYOI** is tenancy (`customer-tenant`), not “the Cursor class.” Deferred: `customer-tenant` + `managed` field on customer compute (same axes; later provider/reach).



### Secrets Externalization

Secrets never live in casts or forged definitions. HQ issues credentials at materialization time.

**What is built:** OpenBao on hq-host (loopback HTTPS); AppRole for materialize; KV paths for commercial model keys and field SSH; LiteLLM commercial sync helpers under `hq/hq-tools/secrets/`.

**How operators use it (summary):**

1. Keep OpenBao unsealed on hq-host after reboot (`openbao-unseal-once.sh`).
2. AppRole cabinet files stay host-local under `~<agent-user>/.openbao/` — never commit them.
3. Adapters with `openbao.enabled` fetch the field SSH key at materialize time.
4. Commercial LiteLLM keys sync via `openbao-sync-litellm-commercial.sh` onto the gateway host.
5. ChatGPT subscription OAuth is host-local on the LiteLLM host — see `hq/hq-tools/secrets/CHATGPT-OAUTH.md` (not OpenBao-synced).

Checked-in mirrors (no secrets): `litellm_config.commercial.example.yaml`, `openbao.hcl.example`. Authoritative reconstruction: [Appendix Implementation.G — OpenBao](#appendix-implementationg--openbao-commissioning-cli-sequence-hq-host).

**Not Implemented.** full Release secret coverage (Slack tokens, OpenAI Codex OAuth, memorySearch key, and similar remain release gaps).

### Inference Catalog (LiteLLM)

HQ binds OpenAI-compatible model ids through a LiteLLM gateway. Sandbox catalog includes **OAW virtuals** (gateway-owned HA), discrete local Ollama routes, and commercial routes (Kimi, xAI Grok, ChatGPT OAuth). Bindings set `inference.baseUrl` and `inference.modelId`; adapters configure the runtime against that gateway.

**Present (gateway HA):** Field commission default is `oaw/commission` with ordered backends **GPU qwen → Kimi → Grok**. Background health is scoped to that virtual (`background_health_check_model_groups`) and **must not** ignore 408/timeouts (`health_check_ignore_transient_errors` stays off) — dead GPU fails as timeout, and ignoring those left qwen on the request path. With routing healthy, commission chat settles near direct Kimi latency (~1–2s) after the health/cooldown state is warm. Discrete ids / ChatGPT are not background-probed. `oaw/smoke-local` is plumbing only. OpenClaw/Hermes bind the virtual primary (no client fallback HA). Catalog: `hq/hq-tools/secrets/litellm_config.commercial.example.yaml`.

**Still Release R6:** token/complexity escalation (`fallback_on_condition_list`), Redis multi-replica router state, budget/spend tiers, and task-class composable routing. The current build uses one HQ-selected virtual (or discrete id) per agent.

**How to smoke the gateway (on model-host):**

```bash
bash ~/smoke-litellm-models.sh   # required: oaw/commission + oaw/smoke-local + liveliness
INCLUDE_DISCRETE=1 bash ~/smoke-litellm-models.sh   # optional raw discrete matrix
```

Repo copy of the script: `hq/hq-tools/secrets/smoke-litellm-models.sh`.

**How to run a multi-model comparative interview (on hq-host):**

```bash
bash hq/hq-tools/control-plane/run-model-matrix-interview.sh
# PUSH_ORIGIN=0 to skip auto-commit/push of the combined report
```

Output: one summary-first combined report under `hq/ops/health-checks/` (current runner names files `model-matrix-baseline-comparative-v1-<stamp>.{md,json}` after the sandbox interview script). `ollama/llama3.2:3b` is plumbing/smoke-only, not a commissioning baseline.

### Deployment and Lifecycle Operations

#### Agent Field Ops

Product shape includes deploy, commission-agent, patch-agent, migrate-agent, decommission-agent, and decommission-node as artifact-driven field actions.

**Not Implemented.** as a standalone `agent-field-ops.sh` framework.
**Present substitute:** operator-invoked runtime adapter CLIs (`materialize-all`, smoke, suite, interview) against named bindings and hosts.
HQ automation of the same agents: [Deployment and Lifecycle Operations](#deployment-and-lifecycle-operations).

#### Runtime Installers (inventory-class on-target scripts)

**Not Implemented.** / **Rejected** as Foundry-driven hidden-inventory installers. Adapter materialize paths replace that model for managed commissions.

### Field Agent Registry

**Not Implemented.** Directory stub only. Authority split with Compute Inventory remains part of the product shape (registry authoritative for agent residence/lifecycle; compute inventory authoritative for infrastructure).

### Compute Inventory

**Present:** `hq/ops/compute/compute-inventory.csv` records sandbox hosts. Humans create LXC containers and **add/retire inventory rows**. HQ automation **assumes** hosts from inventory and may update **status** / agent-slot occupancy (`inventory-host.py`). Compute create/destroy/template rollback remain **HQ operator tasks**; agents must not perform them. Hypervisor API automation is **Release R2.6**.

**Not Implemented.** refined multi-tenant schema beyond CSV; automated inventory row add/retire.

### Deployment Target Model

**Present practice:** operators provision baseline OAW containers (agent1 user, SSH, expected layout) and register them in compute inventory. Adapters and `managed-infra` **assume** that baseline and do not create VMs in the current build.

**Present:** deployment providers under `hq/hq-tools/deployment-providers/` — `managed-infra` (managed / operator-tenant; sink `host_assume_preprovisioned`) and `git-kit-issued` (issued kits). Proxmox host create/destroy is deferred to Release.

HQ managed-field orchestration: `hq/hq-tools/control-plane/deploy/bin/deploy-managed-field.py` (mediate → inventory assume → materialize-all → lineage). Lineage schema: `hq/hq-tools/schemas/deploy-lineage.schema.json`.



### Deployment providers

**Present:** provider manifests separate runtime adapters from tenancy sinks.

| Provider | Tenancy | Operability | Sink |
| -------- | ------- | ----------- | ---- |
| `managed-infra` | `operator-tenant` | `managed` | Assume preprovisioned operator hosts + inventory status; hypervisor create deferred to Release |
| `git-kit-issued` | `customer-tenant` (+ `operator-tenant` kits) | `issued` | Commit-locked commission kit (contentHash + optional git SHA; GitHub push via injected token) |

Schema: `hq/hq-tools/schemas/deployment-provider.schema.json`.

#### Managed-field deploy

```bash
python hq/hq-tools/control-plane/deploy/bin/deploy-managed-field.py \
  --request hq/hq-tools/control-plane/placement/examples/deployment-request.baseline-field-openclaw.json \
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.example.json \
  --hostname agent-host-01 --dry-run
```

Per-agent LiteLLM model comes from the deployment request (`inference.litellmModelId`) and is merged into bindings for materialize. Lineage records `selectedPlacementRowId`, **resolved axes** (tenancy / operability / fidelity / optional ux), mediation outcome, host, and model id — never secret values.

### Customer and Channel Operations

#### Onboarding Flow / Customer Communication Channels / Routing / Supervisor Escalation

**Not Implemented.** (customer communication channel binding remains out of band). Product shape is described in Customer Journey §6–8.

### Backups, Audit, and Operations Hygiene

#### Backup Model / Audit Trails / Sudo Audit / Heartbeats / Rollback

**Declared stub.** Adapter `export-state` / `import-state` refuse (exit 3). Host/template rollback remains an HQ operator responsibility below the runtime boundary. Unified backup/audit/heartbeat subsystems are **Not Implemented.**

### Health Checks and Comparative Evidence

**What is built:**

| Surface                     | How to use it                                                                                                                     |
| --------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| Commission suite            | Adapter`commission-suite` / `materialize-all` (suite schema: Forge [Commissioning Suite](#commissioning-suite-forge-adjacent)) |
| `interview-agents`        | `python3 hq/hq-tools/runtime-adapters/shared/bin/interview-agents.py …` → stamped MD/JSON under `hq/ops/health-checks/`              |
| Model matrix                | `bash hq/hq-tools/control-plane/run-model-matrix-interview.sh` → combined summary-first report                                      |
| Human comparative interview | Worksheets under`hq/hq-tools/runtime-adapters/hermes/evidence/`                                                                          |

These surfaces verify commission fidelity across runtimes. Forward sequencing remains in the roadmap.

#### How to run the commissioning suite

```bash
python3 hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py commission-suite \
  --forged forge/ops/agents-forged/morgan/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/<customer-or-host>.morgan.json

python3 hq/hq-tools/runtime-adapters/hermes/bin/materialize.py commission-suite \
  --forged forge/ops/agents-forged/morgan/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/hermes/bindings/<customer-or-host>.morgan.json
```

`materialize-all` chains smoke then suite after materialize. Comparative human-style interviews use `hq/hq-tools/runtime-adapters/shared/bin/interview-agents.py` (see HQ health-checks).

### Adapter Contract

**Present (partial):** OpenClaw and Hermes implement the shared verb-object materialize surface and many shared primitives.

Platform role: Architecture [Runtime adapters](#runtime-adapters).

Operator sequences and pathway inventories: [Appendix Implementation.A](#appendix-implementationa--openclaw-runtime-provisioning-evidence), [Appendix Implementation.B](#appendix-implementationb--hermes-runtime-provisioning-evidence), [Appendix Implementation.D](#appendix-implementationd--complete-openclaw-adapter-sequence-bindings-driven).

### Placement Mediation

**Present:** library + CLI under `hq/hq-tools/control-plane/placement/` — allowed placement × adapter × provider → `compatible` / `compatible-with-approved-degradation` / `incompatible`. Author-forbidden placements always mediate to `incompatible`. No silent degradation outside an allowed placement. Cast→allowed-placements check: `cast_constraints.py` / `bin/check-allowed-placements.py`.

Platform role: Architecture [Placement](#placement).

Self-check: `python hq/hq-tools/control-plane/placement/examples/selfcheck.py`.

**Not Implemented.** as an automated HQ “best route” chooser wired into live request boards (deploy/issue paths enact the selected route).

### PABS Runtime Interface

**Not Implemented.** on the managed path.

**See Roadmap (PABS).**

### Identity and Policy Platform

**Not Implemented.** Keycloak / OpenFGA / OPA / SPIFFE-SPIRE.

**Present (partial):** OpenBao secret externalization — see [Secrets Externalization](#secrets-externalization) and [Appendix Implementation.G](#appendix-implementationg--openbao-commissioning-cli-sequence-hq-host).

Platform role: Architecture [Identity and policy (destination)](#identity-and-policy-destination).

**See Roadmap (R1 identity and policy).**

### Migratable Instance State (adapters)

**Declared stub.** Adapter `export-state` / `import-state` refuse (exit 3).

**See Roadmap (R4 like-runtime migration).**

### Observability

**Not Implemented.** OpenTelemetry / Langfuse as the normative observability path.

**See Roadmap (R3 observability).**

### Artifact distribution

**Not Implemented.** Signed OCI release distribution for casts, forged agents, adapters, and capability packs.

**See Roadmap (R5 trusted artifacts).**

# Appendix Overview.A — Purpose bars (vision clarity)

This appendix unpacks the Purpose statement into explicit product bars and situates them among durable market **archetypes**. It is a product-design reading — not a competitive claim, market ranking, vendor scorecard, or survey of current offerings.

**How to read (matrix legend):**

Icons describe whether each **OAW purpose bar** is a design objective of that **archetype** — not a quality rating of any named product.

| Icon | Meaning                                                                    |
| ---- | -------------------------------------------------------------------------- |
| 🟩   | A design objective of this archetype (as OAW defines this bar)     |
| 🟨   | Adjacent or partial — touched, but not a primary objective as stated here |
| 🟥   | Not an objective of this archetype                                         |

The OAW row is the **purpose target**, not a claim that every bar is already landed (see Implementation for the current build census). Named vendors are omitted so the taxonomy does not drift with the market.

**Hard gates for the intended customer:** (1) non-technical floor and (2) workspace data sovereignty **without** requiring the customer to operate an AI stack. The intended user qualifies by communicating in a supported natural language and using familiar collaboration surfaces (Slack, Discord, and similar) — not by Docker, platform configuration, or an “AI operator” role.

### Overview.A.1 Purpose bars

| Bar                                 | Meaning                                                                                                                                                                                                             |
| ----------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Non-technical floor                 | Communicates in a supported natural language; familiar with Slack/Discord-class chat. No Docker, no platform config, no AI-operator role.                                                                           |
| No stack operation                  | User does not install, harden, or operate agent runtimes, models, hosts, or adapters.                                                                                                                               |
| Teams of assistants                 | Multiple role-shaped employees/assistants as a first-class product, not one generic chatbot.                                                                                                                        |
| Lives in user's digital environment | Assistant presence is in the user's collaboration surfaces / workspace, not only a detached vendor chat silo.                                                                                                       |
| Workspace data sovereignty          | Agent workspace/relationship state stays with the agent's operating environment; OAW does not share that data with third parties (not a vendor chat silo that trains on or redistributes customer context). |
| Agent-platform capability class     | Aims at the capability class of modern agent platforms (tools, persistence, multi-step work), not chat-only Q&A.                                                                                                    |
| Commercial model option             | Can bind frontier commercial models when the customer chooses that trade-off.                                                                                                                                       |
| Privacy-oriented model option       | Per-agent option for privacy-oriented inference (e.g. OAW-hosted open models under a declared privacy posture) — not requiring the customer to self-host model weights.                                    |
| Per-agent cost/privacy choice       | Cost and privacy posture are configurable agent-by-agent, while minimizing capability trade-offs.                                                                                                                   |

### Overview.A.2 Market archetypes

| Archetype                                  | What it stands for                                                                                                                              |
| ------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| Vendor-hosted general assistants           | Low-friction chat; workspace and inference operated by the vendor.                                                                              |
| Vendor-hosted digital-workforce services   | Role-shaped assistants delivered as managed SaaS.                                                                                               |
| Managed private enterprise AI              | Vendor-operated private deployments designed for enterprise governance and procurement.                                                         |
| Operator-administered collaborative agents | Shared agent environments assembled and maintained by an internal technical operator.                                                           |
| Self-hosted integrated agent platforms     | Complete multi-agent products installed and operated in customer-controlled infrastructure.                                                     |
| Self-hosted agent runtime substrates       | Foundational runtimes providing tools, persistence, and communication surfaces; require a product or operations layer above them.               |
| **OAW (target)**             | Managed teams of role-shaped assistants with placement sovereignty and per-agent inference choices, without requiring customer stack operation. |

Self-hosted agent runtime substrates (OpenClaw and Hermes via runtime adapters) are **parts of the OAW stack**, not rivals for the customer-facing purpose. The matrix scores the substrate archetype for capability and sovereignty — and the non-technical / no-ops gap the managed product layer closes.

### Overview.A.3 Objective-scope matrix

Rows are archetypes (plus the OAW purpose target). Columns are the bars in §A.1. Cells use the legend above (🟩 / 🟨 / 🟥).

| Archetype                                  | Non-tech floor | No stack ops | Teams of assistants | Lives in user's environment | Workspace sovereignty | Agent-platform capability | Commercial models | Privacy-oriented models | Per-agent cost/privacy |
| ------------------------------------------ | :------------: | :----------: | :-----------------: | :-------------------------: | :-------------------: | :-----------------------: | :---------------: | :---------------------: | :--------------------: |
| **OAW (target)**             |       🟩       |      🟩      |         🟩         |             🟩             |          🟩          |            🟩            |        🟩        |           🟩           |           🟩           |
| Vendor-hosted general assistants           |       🟩       |      🟩      |         🟥         |             🟨             |          🟥          |            🟨            |        🟩        |           🟥           |           🟥           |
| Vendor-hosted digital-workforce services   |       🟩       |      🟩      |         🟨         |             🟨             |          🟥          |            🟨            |        🟩        |           🟥           |           🟥           |
| Managed private enterprise AI              |       🟥       |      🟩      |         🟨         |             🟨             |          🟨          |            🟨            |        🟩        |           🟨           |           🟨           |
| Operator-administered collaborative agents |       🟥       |      🟨      |         🟩         |             🟨             |          🟥          |            🟩            |        🟩        |           🟥           |           🟨           |
| Self-hosted integrated agent platforms     |       🟥       |      🟥      |         🟩         |             🟩             |          🟩          |            🟩            |        🟩        |           🟨           |           🟨           |
| Self-hosted agent runtime substrates       |       🟥       |      🟥      |         🟨         |             🟩             |          🟩          |            🟩            |        🟩        |           🟨           |           🟨           |

### Overview.A.4 Vision reading

Existing archetypes typically optimize either **managed accessibility** or **customer-operated sovereignty**. OAW's purpose is to combine managed accessibility with placement sovereignty. That is a product-design distinction, not a claim that no individual offering spans both.

- **Camp A** (vendor-hosted general assistants / digital-workforce services): non-technical access is a design objective; workspace sovereignty and OAW's privacy/cost posture generally are not.
- **Camp B** (self-hosted integrated platforms and runtime substrates): sovereignty and agent-platform capability are design objectives; a non-technical floor and no-stack-operation customer experience generally are not.

OAW's purpose sits where those camps diverge: **agent-platform capability and workspace sovereignty, delivered to people who should not have to operate the stacks that already provide that power** — with Foundry → Forge → HQ as the managed product layer, and runtime substrates (and further adapters) as the machinery underneath.

**Judgment notes:** 🟨 means the archetype touches the bar without treating it as a primary objective in OAW's sense (for example, enterprise “private AI” is not the same as per-agent OAW-hosted open models under a declared privacy posture; self-hosted platforms can often run local model weights — a stronger DIY claim than OAW's declared privacy-oriented model option — while showing 🟥 on the non-tech / no-ops bars, because those are not customer-facing objectives of that archetype).

---

---

---

# Appendix Architecture.A — Technology Reference Matrix

Companion to Architecture [Platform map](#platform-map) and [Adopted components](#adopted-components).

The following matrix provides references to supporting technology projects mentioned in the roadmap and their anticipated relationships to the OAW technology stack.

| Layer                            | Technology                   | OAW relationship                      | Official project reference                                        | Notes                                                                                                                                                                                                                                                                                                       |
| -------------------------------- | ---------------------------- | --------------------------------------------- | ----------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Digital employee experience      | Open Agent Workbench               | **OAW platform contribution**           | [Open Agent Workbench](https://github.com/4jeffclark/openagentworkbench)     | Customer-facing product, lifecycle, governance, and relationship model.                                                                                                                                                                                                                                     |
| Agent definition                 | Forged Agent Definition      | **OAW platform contribution**           | [Open Agent Workbench](https://github.com/4jeffclark/openagentworkbench)     | Runtime-neutral semantic definition of an agent archetype.                                                                                                                                                                                                                                                  |
| Agent lifecycle                  | Foundry / Forge / HQ         | **OAW platform contribution**           | [Open Agent Workbench](https://github.com/4jeffclark/openagentworkbench)     | Curate, compose, materialize, supervise, migrate, and retire agents.                                                                                                                                                                                                                                        |
| Portable capabilities            | PABS                         | **Adopt product / companion**           | [portableagentcommons/pabs](https://github.com/4jeffclark/portableagentcommons/tree/main/pabs)     | Portable capability packaging, workflow contracts, execution closure, and reusable domain behavior. MVP: prompt-primary pack acquisition via OAW agent-to-agent against commit-locked intent, with HQ evidence gates.                                                                                       |
| Shared workspace                 | PASW                         | **Adopt standard / companion**          | [portableagentcommons/pasw](https://github.com/4jeffclark/portableagentcommons/tree/main/pasw)     | Portable Agent Shared Workspace. Spec: [`portableagentcommons/pasw`](https://github.com/4jeffclark/portableagentcommons/tree/main/pasw). Roster (`roster.csv`) entitles every participant to all projects in that PAC; compartmentalize with additional PACs. Formal per-project binding inside one PAC is not required.     |
| Granular skills                  | Agent Skills                 | **Adopt standard**                      | [Agent Skills](https://agentskills.io/)                            | Standard packaging for reusable low-level skills. PABS composes rather than replaces them.                                                                                                                                                                                                                  |
| Tool and data interoperability   | Model Context Protocol (MCP) | **Adopt standard**                      | [Model Context Protocol](https://modelcontextprotocol.io/)         | Primary mechanism for discovering and using external tools, resources, prompts, and customer services.                                                                                                                                                                                                      |
| Agent interoperability           | Agent2Agent Protocol (A2A)   | **Adopt standard**                      | [A2A Protocol](https://a2a-protocol.org/)                          | Structured communication and delegation between autonomous agents.                                                                                                                                                                                                                                          |
| Durable workflow                 | Temporal                     | **Adopt product**                       | [Temporal](https://temporal.io/)                                   | Long-running approvals, retries, deployment orchestration, timers, and lifecycle operations.                                                                                                                                                                                                                |
| Authorization                    | OpenFGA                      | **Adopt product**                       | [OpenFGA](https://openfga.dev/)                                    | Relationship-based authorization between customers, agents, supervisors, and resources.                                                                                                                                                                                                                     |
| Policy engine                    | Open Policy Agent            | **Adopt product**                       | [Open Policy Agent](https://www.openpolicyagent.org/)              | Policy-as-code enforcement outside the language model.                                                                                                                                                                                                                                                      |
| Human identity                   | OpenID Connect               | **Adopt standard**                      | [OpenID Connect](https://openid.net/developers/how-connect-works/) | Human authentication and identity federation.                                                                                                                                                                                                                                                               |
| Delegated authorization          | OAuth 2.0                    | **Adopt standard**                      | [OAuth 2.0](https://oauth.net/2/)                                  | Scoped delegated authorization to customer services.                                                                                                                                                                                                                                                        |
| Strong authentication            | WebAuthn                     | **Adopt standard**                      | [WebAuthn](https://www.w3.org/TR/webauthn-3/)                      | Passkey and hardware-backed user authentication.                                                                                                                                                                                                                                                            |
| Enterprise provisioning          | SCIM                         | **Adopt standard**                      | [SCIM RFC 7644](https://www.rfc-editor.org/rfc/rfc7644)            | Enterprise user and group provisioning.                                                                                                                                                                                                                                                                     |
| Identity provider                | Keycloak                     | **Replaceable implementation**          | [Keycloak](https://www.keycloak.org/)                              | Planned identity provider for OIDC, OAuth, federation, and account management.                                                                                                                                                                                                                              |
| Workload identity                | SPIFFE                       | **Adopt standard**                      | [SPIFFE](https://spiffe.io/)                                       | Cryptographic identity model for deployed agents and infrastructure services.                                                                                                                                                                                                                               |
| Workload identity implementation | SPIRE                        | **Adopt product**                       | [SPIRE](https://spiffe.io/docs/latest/spire-about/)                | SPIFFE implementation for workload attestation and credential issuance.                                                                                                                                                                                                                                     |
| Secrets                          | OpenBao                      | **Adopt product**                       | [OpenBao](https://openbao.org/)                                    | Runtime secret issuance and lifecycle management.                                                                                                                                                                                                                                                           |
| Source authoring                 | Git                          | **Primary authoring standard**          | [Git](https://git-scm.com/)                                        | Human-authored source of truth during development.                                                                                                                                                                                                                                                          |
| Release distribution             | OCI                          | **Adopt standard**                      | [Open Container Initiative](https://opencontainers.org/)           | Common artifact format and distribution conventions for released artifacts.                                                                                                                                                                                                                                 |
| OCI artifact tooling             | ORAS                         | **Adopt product**                       | [ORAS](https://oras.land/)                                         | Registry storage and distribution for non-container OCI artifacts.                                                                                                                                                                                                                                          |
| Supply-chain signing             | Sigstore                     | **Adopt standard and tooling**          | [Sigstore](https://www.sigstore.dev/)                              | Artifact signing, identity-linked verification, and transparency.                                                                                                                                                                                                                                           |
| Build provenance                 | SLSA                         | **Adopt standard**                      | [SLSA](https://slsa.dev/)                                          | Supply-chain levels and provenance attestations.                                                                                                                                                                                                                                                            |
| Software bill of materials       | SPDX                         | **Adopt standard**                      | [SPDX](https://spdx.dev/)                                          | Primary SBOM format for software-component and license inventory.                                                                                                                                                                                                                                           |
| Observability                    | OpenTelemetry                | **Adopt standard**                      | [OpenTelemetry](https://opentelemetry.io/)                         | Unified traces, metrics, and logs across the stack. Release R3 adopts as the normative observability path.                                                                                                                                                                                           |
| LLM observability and evaluation | Langfuse                     | **Adopt product**                       | [Langfuse](https://langfuse.com/)                                  | Prompt, trace, evaluation, and experiment workflows above OpenTelemetry. Release R3; routing instrumentation continues in R6.                                                                                                                                                                        |
| Model gateway                    | LiteLLM                      | **Adopt product**                       | [LiteLLM](https://docs.litellm.ai/)                                | OAW model gateway. OpenClaw and Hermes call LiteLLM; virtual models map to Ollama and commercial backends. Current build: one model (or OAW virtual) per agent (HQ binding); gateway HA (ordered backends + health) behind `oaw/commission`. Release: composable/dynamic routing by task complexity (R6). Near-free backends are acceptable for smoke; higher-quality models are selected without changing casts. |
| Local inference endpoint         | Ollama                       | **Adopt product**                       | [Ollama](https://ollama.com/)                                      | Local on-prem model execution (primary) plus optional Ollama Cloud for overflow/eval. Reached through LiteLLM. Keep at least one true local model in the operating prototype path.                                                                                                                          |
| External model endpoint          | OpenRouter                   | **Adopt product**                       | [OpenRouter](https://openrouter.ai/)                               | External catalog including near-free open-weight and frontier models, reached through LiteLLM. Near-free tiers are acceptable for smoke; production paths prefer paid open-weight or frontier as quality needs grow. Optional BYOK/ZDR. Do not use Auto Router for governed agent paths.                    |
| Agent runtime                    | OpenClaw                     | **Optional replaceable implementation** | [OpenClaw](https://github.com/openclaw/openclaw)                   | Supported execution environment via runtime adapter. Uses LiteLLM as the configured model provider. Any OAW agent should be runnable here; translation completeness depends on the adapter capability profile.                                                                                      |
| Agent runtime                    | Hermes Agent                 | **Optional replaceable implementation** | [Hermes Agent](https://github.com/NousResearch/hermes-agent)       | Additional supported execution environment via runtime adapter. Uses LiteLLM as the OpenAI-compatible model proxy. Same forged archetype should materialize without re-curation; fidelity may differ where Hermes cannot express a behavior natively.                                                       |
| Infrastructure as code           | OpenTofu                     | **Adopt product**                       | [OpenTofu](https://opentofu.org/)                                  | Declarative infrastructure provisioning.                                                                                                                                                                                                                                                                    |
| Configuration management         | Ansible                      | **Adopt product**                       | [Ansible](https://www.ansible.com/)                                | Host and service configuration management.                                                                                                                                                                                                                                                                  |
| Container and VM orchestration   | Proxmox API                  | **Adopt product**                       | [Proxmox VE API](https://pve.proxmox.com/pve-docs/api-viewer/)     | Private-cloud substrate and orchestration for agent containers and VMs. Provision, start, stop, and manage workloads directly through the Proxmox API — no separate container orchestrator.                                                                                                                |
| Communication surface            | Slack                        | **Replaceable implementation**          | [Slack](https://slack.com/)                                        | Human-visible collaboration and supervisory surface, not the underlying machine protocol.                                                                                                                                                                                                                   |

## Design rule

Whenever OAW introduces a new subsystem, the first architectural question should be:

> **Does an established open standard or mature open-source project already solve this layer?**

If the answer is **yes**, OAW should generally integrate, profile, or govern that technology rather than duplicate it.

OAW's long-term value lies not in replacing the open ecosystem, but in assembling it into a coherent, trusted digital-employee platform that is approachable by non-technical users.

The architectural objective is therefore:

> **Invent only what is unique to OAW. Adopt standards everywhere else.**

---

---

# Appendix Implementation.A — OpenClaw Runtime Provisioning Evidence

> Appendices Implementation.A–G record operator commissioning sequences. Neutral example hostnames (`hq-host`, `agent-host-01`, `runtime-01`) are labels, not a live private-lab inventory. Live operator inventory lives in an instance checkout.

OpenClaw provisioning census and evidence. Pathway/enactment doctrine: Overview — [Runtime Adapters and Enactment](#runtime-adapters).

**Status:** OpenClaw runtime provisioning census and operator evidence for [Runtime adapters](#runtime-adapters). Normative commission runbook: [Appendix Implementation.D](#appendix-implementationd--complete-openclaw-adapter-sequence-bindings-driven). Adapter tree: `hq/hq-tools/runtime-adapters/openclaw/`.

**PABS references:** PABS lives in [portableagentcommons](https://github.com/4jeffclark/portableagentcommons). This appendix records OpenClaw-specific surface implications.

**Scope:** how OAW materializes a forged archetype onto OpenClaw using declared pathways and enactments. Doctrine (hybrid CLI/API + filesystem materialization + commissioning dialogue; trust boundaries outside free-form conversation) lives in Overview — Runtime Adapters and Enactment. Hermes is stated separately in [Appendix Implementation.B](#appendix-implementationb--hermes-runtime-provisioning-evidence).

**Column vocabulary (operational recipe order)**

Read each provisioning row left-to-right as:

> To **[Objective]**, **[Actor]** consumes **[Input]** from **[Origin]** (under **[Owner]**), applies **[Enactment]** via **[Interface]**, and produces **[Runtime artifact]**.

| Column                     | Meaning                                                                                                                                     |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| **Objective**        | The provisioning task as a verb/object goal                                                                                                 |
| **Actor**            | Who performs the step (qualified HQ roles)                                                                                                  |
| **Origin**           | Where the actor looks up intent (cast inventory, forged fields, HQ request, adapter policy)                                                 |
| **Input**            | The portable forged field or HQ binding record consumed                                                                                     |
| **Enactment**        | Preferred style of realization (see §6)                                                                                                    |
| **Interface**        | Pathway class used (Host/OS CLI, Runtime CLI, Filesystem, Agent-to-agent prompt, etc.)                                                      |
| **Runtime artifact** | Literal OpenClaw artifact or surface touched;`—` when the step is not OpenClaw material                                                  |
| **Owner**            | Where definitional truth lives:`Forged Agent`, `HQ(…)`, `OAW Compute`. Custody annotation — not a transmission destination. |

### Implementation.A.1 Assumptions (OpenClaw managed path)

- Greenfield sandbox host (LXC or equivalent).
- HQ installs and pins OpenClaw (pre-baked running image is an acceptable later optimization).
- LiteLLM is reachable; per-agent model binding is an HQ concern.
- Managed Slack provisioning remains out of band until the roadmap agent–human Slack package (**See Roadmap.**).
- Commissioning baseline is conversational thin-context smoke for forged **baseline** (sandbox id; not Alfred).
- Secrets are issued externally (OpenBao) and must not appear as plaintext in forged definitions or adapter-generated stored config for covered paths.

### Implementation.A.2 OpenClaw surface notes

- Non-interactive baseline setup exists (`openclaw onboard --non-interactive --accept-risk`, plus `openclaw config get|set|patch|validate`).
- Scripted runtime conversation exists (`openclaw agent --agent … --message/--message-file … --json`; Gateway-backed or `--local`).
- First-run **bootstrap ritual** is a real hazard: a new workspace may seed `BOOTSTRAP.md` and run a free-form identity conversation that writes `IDENTITY.md` / `USER.md` / `SOUL.md`, then deletes `BOOTSTRAP.md`.
- Escape hatch for pre-seeded workspaces: `--skip-bootstrap` / `agents.defaults.skipBootstrap`.
- Primary context is multi-file under the workspace (`IDENTITY.md`, `SOUL.md`, `AGENTS.md`, and related bootstrap files).
- SecretRef / env-backed credential modes exist; prefer them over baking keys into tracked files.
- OpenClaw skills provide a concrete runtime-native landing zone for one thin PABS natural-language router/executor. Embedded PABS skills remain inside pack execution copies rather than being installed individually into OpenClaw.
- Workspace `AGENTS.md`, memory files, and local registry/config files can persist PABS operating policy and bindings across sessions, but the adapter must render them as projections of Forge locks and HQ state.
- An agent-managed read-only pack cache and a separate durable user datastore are compatible with PABS. Default logical pattern: `{userDatastoreRoot}/{userId}/{packId}/`, using the manifest pack ID rather than repository URL or display name.
- PABS reports may deliver through Slack attachments when that surface is bound.
- Model alias drift, edit-trigger loops, gateway interruption, search-provider quota, broken fallback tooling, and package execution failures are OpenClaw-instance hazards. The adapter must preflight and expose them rather than attribute them to PABS.

#### Thumbnail flow (managed OpenClaw path)

1. **Deterministic platform action** — provision host; install pinned OpenClaw; issue secrets to env/SecretRefs; do not ask the agent to install the runtime.
2. **Schema-validated runtime CLI/API** — non-interactive onboard with LiteLLM/custom endpoint bindings; **`--skip-bootstrap`**; validate config and gateway health.
3. **Filesystem materialization** — adapter materializes forged persona/context into workspace primary files; ensure workspace will not re-enter the identity ritual; no live `BOOTSTRAP.md` for OAW-managed agents.
4. **Schema-validated runtime CLI/API** — instance bindings (agent/workspace, model, tool/sandbox posture).
5. **Tool-gated agent mutation (optional)** — only for soft gaps lacking stable transforms; curated setup tools with HQ validation.
6. **Scripted commissioning dialogue** — via scripted runtime conversation (`openclaw agent … --json`) early, and/or agent-to-agent prompt later; checkpoint persona/role/boundaries; treat as smoke proof.
7. **Evidence gate** — deterministic validators confirm health, persona files, and no embedded secrets for covered paths; record commission receipt.

**OpenClaw-specific rule:** do not leave default `BOOTSTRAP.md` identity ritual as the path to "become the forged agent." That optimizes for conversational setup at the expense of forged-archetype reproducibility.

### Implementation.A.3 PABS interface (OpenClaw)

**OpenClaw product rule:** one thin OpenClaw skill for natural-language intent routing, runtime registry/cache/binding, and generic PABS execution handoff for all approved packs. Pack-native skills stay inside pack execution copies — not installed individually as OpenClaw skills.

**Adapter obligations:** materialize the single thin skill; project lock/binding state; preflight capabilities; validate the complete declared execution graph and contracts; distinguish complete / scaffold / degraded / failed; never silently advance refs or hide required-tool failure.

**Non-claims:** transfer of the PABS execution model does not imply deterministic output parity across agents or runtimes.

**PABS:** [portableagentcommons](https://github.com/4jeffclark/portableagentcommons).

### Implementation.A.4 OpenClaw provisioning mental model

OpenClaw provisioning mental model. Forged field names follow `forge/schemas/forged-agent-definition.schema.json` and adapter maps.

Column order: **Objective → Actor → Origin → Input → Enactment → Interface → Runtime artifact → Owner**.

| Objective                                   | Actor                                                                                                | Origin                                                  | Input                                                                                       | Enactment                                                                       | Interface                                                      | Runtime artifact                                                | Owner                                         |
| ------------------------------------------- | ---------------------------------------------------------------------------------------------------- | ------------------------------------------------------- | ------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------- | -------------------------------------------------------------- | --------------------------------------------------------------- | --------------------------------------------- |
| Provision host compute                      | HQ Human                                                                                             | HQ compute inventory / deploy request                   | Instance: host id, resources                                                                | Deterministic platform / deployment-provider action                             | Host/OS CLI (+ Proxmox API later)                              | —                                                              | OAW Compute                           |
| Install agent runtime                       | HQ(Provisioning scripts via runtime adapter)                                                         | Adapter provision-requirements                          | Adapter pin:`openclaw@version`                                                            | Deterministic platform / deployment-provider action                             | Runtime install                                                | openclaw package                                                | OAW Compute                           |
| Start gateway service                       | HQ(Provisioning scripts via runtime adapter)                                                         | Adapter provision-requirements                          | Instance: port/bind/auth mode                                                               | Deterministic platform action, then schema-validated runtime CLI/API            | Runtime CLI · Runtime API                                     | openclaw CLI                                                    | OAW Compute                           |
| Issue runtime secrets                       | HQ(Secrets via OpenBao)                                                                              | Cast declares*requirements* only                      | Forged:`secrets[]` requirements; Instance: OpenBao refs                                   | External secret issuance / injection only                                       | Secret injection                                               | openclaw env / SecretRefs                                       | HQ(secrets)                                   |
| Bind LiteLLM model                          | HQ(Provisioning scripts via runtime adapter)                                                         | Forged: model*capability* requirements                | Instance: LiteLLM virtual model id                                                          | Schema-validated runtime CLI/API                                                | Runtime CLI                                                    | openclaw CLI → openclaw.json                                   | HQ(instance binding)                          |
| Apply tool and sandbox policy               | HQ(Provisioning scripts via runtime adapter)                                                         | Policies, toolboxes (semantic)                          | Forged: tool classes / sandbox posture; Instance may tighten                                | Deterministic platform and/or schema-validated runtime CLI/API                  | Runtime CLI                                                    | openclaw CLI → openclaw.json                                   | Forged Agent + HQ(policy)                     |
| Register agent instance                     | HQ(Provisioning scripts via runtime adapter)                                                         | Archetype id + instance id                              | Instance: agent id, workspace path                                                          | Schema-validated runtime CLI/API                                                | Runtime CLI                                                    | openclaw CLI → openclaw.json                                   | HQ(instance binding)                          |
| Suppress first-wake identity ritual         | HQ(Provisioning scripts via runtime adapter)                                                         | — (runtime hazard control)                             | Adapter policy: skip bootstrap                                                              | Schema-validated runtime CLI/API                                                | Runtime CLI                                                    | openclaw CLI                                                    | HQ(runtime adapter)                           |
| Materialize durable identity                | HQ(Provisioning scripts via runtime adapter)                                                         | `identity/*`                                          | Forged:`identity`                                                                         | Adapter filesystem materialization                                              | Filesystem                                                     | IDENTITY.md                                                     | Forged Agent                                  |
| Materialize durable personality             | HQ(Provisioning scripts via runtime adapter)                                                         | `personality/*`                                       | Forged:`personality`                                                                      | Adapter filesystem materialization                                              | Filesystem                                                     | SOUL.md                                                         | Forged Agent                                  |
| Materialize behavioral principles           | HQ(Provisioning scripts via runtime adapter)                                                         | principles / handbook excerpts                          | Forged:`principles` / `policies` (prose)                                                | Adapter filesystem materialization                                              | Filesystem                                                     | SOUL.md / AGENTS.md                                             | Forged Agent                                  |
| Materialize session operating instructions  | HQ(Provisioning scripts via runtime adapter)                                                         | session-wake intent (today`hidden-session-wake`)      | Forged:`operatingInstructions` (neutral)                                                  | Adapter filesystem materialization                                              | Filesystem                                                     | AGENTS.md                                                       | Forged Agent                                  |
| Materialize memory contract                 | HQ(Provisioning scripts via runtime adapter)                                                         | `memories/*` contracts                                | Forged:`memory` contract                                                                  | Adapter filesystem materialization                                              | Filesystem                                                     | MEMORY.md                                                       | Forged Agent                                  |
| Bind customer user profile                  | HQ(Provisioning scripts via runtime adapter) seeds; HQ(Provisioning Agent ↔ Employee Agent) refines | Onboarding prefs                                        | Instance:`userProfile`                                                                    | Seed by filesystem materialization; refine by commissioning dialogue            | Filesystem · Scripted runtime chat · Agent-to-agent prompt   | USER.md                                                         | HQ(instance binding)                          |
| Configure heartbeat behavior                | HQ(Provisioning scripts via runtime adapter)                                                         | `hidden-heartbeats/*`                                 | Forged:`habits` or `proactive.heartbeat`                                                | Filesystem materialization, or explicit degradation if unsupported              | Filesystem · Runtime CLI                                      | HEARTBEAT.md · openclaw.json                                   | Forged Agent                                  |
| Install event hooks                         | HQ(Provisioning scripts via runtime adapter)                                                         | `reflexes/*/HOOK.md`                                  | Forged: event triggers (neutral)                                                            | Filesystem materialization, or explicit degradation if unsupported              | Filesystem                                                     | workspace/hooks/                                                | Forged Agent                                  |
| Schedule agent habits                       | HQ(Provisioning scripts via runtime adapter)                                                         | `habits/*.json`                                       | Forged:`habits[]` schedule+intent                                                         | Schema-validated runtime CLI/API and/or filesystem materialization              | Runtime CLI · Filesystem                                      | openclaw CLI → cron/                                           | Forged Agent                                  |
| Install agent skills                        | HQ(Provisioning scripts via runtime adapter)                                                         | `skills/*` refs                                       | Forged: locked skill set / digests                                                          | Schema-validated runtime CLI/API and/or filesystem materialization              | Filesystem · Runtime CLI                                      | workspace/skills/                                               | Forged Agent                                  |
| Materialize PABS natural-language interface | HQ(Provisioning scripts via runtime adapter)                                                         | Adapter PABS-interface asset + portable PABS doctrine   | Forged: PABS capability/routing intent; Instance: approved pack set                         | Adapter filesystem materialization                                              | Filesystem · Runtime CLI                                      | one OpenClaw PABS router/executor skill under workspace skills  | HQ(runtime adapter)                           |
| Project PABS registry and binding policy    | HQ(Provisioning scripts via runtime adapter)                                                         | Forge PABS lock + HQ instance binding                   | Locked refs, allowed playbooks, user/context id, datastore binding, capability descriptions | Adapter filesystem materialization                                              | Filesystem                                                     | OpenClaw-local registry/policy/AGENTS or memory projection      | HQ(instance binding)                          |
| Preflight PABS runtime capabilities         | HQ(Provisioning scripts via runtime adapter)                                                         | Pack requirements + adapter capability/fallback profile | Model aliases, Git/network, packages, tools, storage, research providers, delivery surfaces | Deterministic validation                                                        | Host/OS CLI · Runtime CLI · Runtime API                      | compatibility/degradation evidence                              | HQ(commissioning)                             |
| Materialize gateway startup ritual          | HQ(Provisioning scripts via runtime adapter)                                                         | today`hidden-gw-wake`                                 | Not forged — adapter asset                                                                 | Adapter filesystem materialization                                              | Filesystem                                                     | BOOT.md                                                         | HQ(runtime adapter)                           |
| Omit first-boot ritual file                 | HQ(Provisioning scripts via runtime adapter)                                                         | today`hidden-first-wake`                              | Not forged for managed path                                                                 | Omit on managed path                                                            | —                                                             | (no BOOTSTRAP.md)                                               | HQ(runtime adapter)                           |
| Install auth profile bindings               | HQ(Secrets via OpenBao) + HQ(Provisioning scripts via runtime adapter)                               | today`hidden-auth-profiles`                           | Forged: secret*requirements* only                                                         | External secret injection + schema-validated runtime CLI/API                    | Secret injection · Runtime CLI                                | auth-profiles.json                                              | HQ(runtime adapter)                           |
| Apply runtime config                        | HQ(Provisioning scripts via runtime adapter)                                                         | today`hidden-config-json`                             | Not forged — adapter transforms                                                            | Schema-validated runtime CLI/API preferred over opaque file dumps               | Runtime CLI · Filesystem                                      | openclaw CLI → openclaw.json                                   | HQ(runtime adapter)                           |
| Verify persona by commission smoke          | HQ(Provisioning scripts) early; HQ(Provisioning Agent ↔ Employee Agent) later                       | Forged persona + binding context                        | Commission checklist + receipt                                                              | Scripted commissioning dialogue                                                 | Scripted runtime chat (early) · Agent-to-agent prompt (later) | openclaw CLI                                                    | HQ(commissioning)                             |
| Calibrate soft preferences                  | HQ(Provisioning Agent ↔ Employee Agent)                                                             | Customer prefs / relationship                           | Instance preferences; optional memory writes                                                | Scripted commissioning dialogue                                                 | Agent-to-agent prompt · Scripted runtime chat                 | USER.md / MEMORY.md                                             | HQ(commissioning)                             |
| Repair instance under supervision           | HQ(Operator) + HQ(Provisioning Agent calls HQ scripting tools)                                       | —                                                      | Incident record                                                                             | Free-form agent self-configuration only as supervised escape hatch              | Tool-gated mutation · Agent-to-agent prompt · Filesystem     | openclaw.json / workspace files                                 | HQ(supervised ops)                            |
| Bind Slack channel                          | HQ(Provisioning scripts)                                                                             | Comm requirements in forged                             | Forged: channel*requirements*; Instance: channel ids                                      | Deterministic platform / provider action, then schema-validated runtime CLI/API | Host/OS / Slack APIs · Runtime CLI                            | openclaw CLI → openclaw.json                                   | HQ(instance binding)                          |
| Declare hello-world PABS lock               | HQ(Provisioning scripts via runtime adapter)                                                         | PABS refs in cast                                       | Forged: PABS deps resolved to**commit**; Instance: pack bindings                      | Record immutable intent (no install yet)                                        | —                                                             | commission/binding records                                      | Forged Agent + HQ(instance binding)           |
| Acquire PABS via agent-to-agent brief       | HQ(Provisioning Agent ↔ Employee Agent)                                                             | Locked pack intent + PABS standard URL (`portableagentcommons/pabs`)        | Instance: commit-locked distribution URLs                                                   | Scripted commissioning dialogue (prompt-primary learn-standard / learn-packs)   | Agent-to-agent prompt                                          | Employee-acquired pack tree under OpenClaw workspace            | HQ(commissioning)                             |
| Validate PABS acquisition evidence          | HQ(Provisioning scripts via runtime adapter) and/or HQ(Provisioning Agent calls HQ scripting tools)  | Locked pack intent                                      | Expected layout + resolved commit                                                           | Fail closed; human-escalate on mismatch                                         | Host/OS CLI · Runtime CLI · Tool-gated mutation              | Evidence record (rev-parse / layout / checks as spiral-defined) | HQ(commissioning)                             |
| Bind PABS datastores                        | HQ(Provisioning scripts via runtime adapter)                                                         | Playbook requirements + placement policy                | Instance:`{userDatastoreRoot}/{userId}/{packId}/`; optional ephemeral workspace           | Schema-validated runtime CLI/API and/or filesystem materialization              | Filesystem · Runtime CLI                                      | stable user/pack datastore binding + scratch workspace          | HQ(instance binding)                          |
| Prove hello-world PABS playbook             | HQ(Provisioning Agent ↔ Employee Agent) supervised by HQ validation                                 | Allowed playbooks on lock                               | Hello-world playbook id                                                                     | Scripted commissioning dialogue + complete-graph/closure enforcement            | Agent-to-agent prompt · Tool-gated mutation                   | Full playbook result + contract evidence + commission receipt   | HQ(commissioning)                             |
| Deliver PABS output on human surface        | Employee Agent supervised by HQ validation                                                           | Playbook output contract + communication binding        | Validated output artifact and customer-language summary                                     | Scripted commissioning dialogue / runtime tool use                              | Agent-to-agent prompt · Slack/API tool                        | Slack message/file attachment when commissioned                 | HQ(instance binding + commissioning evidence) |

### Implementation.A.5 OpenClaw pathway availability (stated)

| Interface (pathway)           | OpenClaw availability                                 |
| ----------------------------- | ----------------------------------------------------- |
| Host / OS CLI                 | Via HQ / OAW Compute                          |
| Runtime install               | Available                                             |
| Runtime CLI                   | Strong (`config`, `onboard`, `agent`, `cron`) |
| Runtime control API           | Gateway HTTP/RPC available                            |
| Filesystem materialization    | Primary context multi-file workspace                  |
| Scripted runtime conversation | `openclaw agent --json`                             |
| Agent-to-agent prompt         | Later (provisioner agent path)                        |
| Tool-gated agent mutation     | Partial / design as needed                            |
| Secret injection              | SecretRef / env                                       |

### Implementation.A.6 OpenClaw deferred items

**Deferred (See Roadmap):**

- Host baseline policy: HQ-installed OpenClaw vs golden images with skip-bootstrap baselines vs mix.
- Soft workspace layout split between filesystem materialization and commissioning dialogue.
- Structured commission-receipt schema for OpenClaw smoke and PABS validate/prove steps.
- Exact OpenClaw PABS skill name/API, runtime-local registry schema/path, capability-index representation, and division between projected `AGENTS.md`, registry, and memory hints.
- Concrete PABS acquisition and execution-completeness checks (layout, `git rev-parse`, digest, declared-versus-observed workflow/skill/gate graph, output contracts, closure probes) — **See Roadmap (PABS).**
- Concrete approved fallback chain and degraded-result policy per capability class; the adapter must not hard-code providers into PABS semantics.
- Slack moving from out-of-band to pathway-governed commissioning — **See Roadmap (agent–human Slack).**

---

---

# Appendix Implementation.B — Hermes Runtime Provisioning Evidence

Hermes provisioning census and evidence, including the complete Implementation.B.6 adapter sequence. Pathway/enactment doctrine: Overview — [Runtime Adapters and Enactment](#runtime-adapters).

**Status:** Hermes runtime provisioning census and operator evidence for [Runtime adapters](#runtime-adapters). Normative CLI runbook: [Implementation.B.6](#implementationb6-complete-hermes-adapter-sequence-bindings-driven). Adapter tree: `hq/hq-tools/runtime-adapters/hermes/`.

**Scope:** how OAW materializes the **same** forged archetype onto Hermes using declared pathways and enactments. Doctrine lives in Overview — Runtime Adapters and Enactment. OpenClaw is stated separately in [Appendix Implementation.A](#appendix-implementationa--openclaw-runtime-provisioning-evidence) / [Appendix Implementation.D](#appendix-implementationd--complete-openclaw-adapter-sequence-bindings-driven).

**Column vocabulary** matches Appendix Implementation.A (operational recipe order).

### Implementation.B.1 Assumptions (Hermes managed path)

- Greenfield sandbox host (LXC or equivalent), distinct from or dual to the OpenClaw sandbox host.
- HQ installs and pins Hermes (pre-baked running image is an acceptable later optimization).
- LiteLLM is reachable; per-agent model binding is an HQ concern.
- Slack human-surface commissioning is out of band until the roadmap agent–human Slack package (**See Roadmap.**).
- Commissioning baseline is conversational thin-context smoke for forged **baseline** on Hermes (sandbox id; not Alfred).
- Secrets are issued externally and must not appear as plaintext in forged definitions or adapter-generated stored config for covered paths.

### Implementation.B.2 Hermes surface notes

- Non-interactive / CLI setup exists (`hermes setup --non-interactive`, `hermes config set`, `hermes model`, `hermes tools`, `hermes doctor`).
- Scripted runtime conversation exists (`hermes chat -q …`, with profile selection via `hermes -p …`).
- No first-wake identity interview ritual; Hermes auto-seeds a default `SOUL.md` if missing and **does not overwrite** an existing `SOUL.md`.
- Durable identity is primarily `$HERMES_HOME/SOUL.md` (system-prompt slot #1). `AGENTS.md` is project/ops context.
- Config/secrets split: `config.yaml` for non-secrets; `.env` for secrets/tokens.
- Instance isolation via profiles / `HERMES_HOME`.
- Blank Slate setup can start from a minimal tool surface — useful for governed OAW baselines.
- `hermes claw migrate` can import OpenClaw footprints; useful as learning/escape aid only — **not** OAW's primary forged→Hermes materialization path.
- LiteLLM fits as a custom OpenAI-compatible endpoint (`base_url` + env key).

#### Thumbnail flow (managed Hermes path)

1. **Deterministic platform action** — provision host; install pinned Hermes; create profile / `HERMES_HOME`; inject secrets into `.env`.
2. **Schema-validated runtime CLI/API** — non-interactive or targeted setup; bind LiteLLM virtual model; prefer minimal/Blank Slate tool surface for early smoke.
3. **Filesystem materialization** — write forged **baseline** identity/context into `SOUL.md` before first governed chat; optionally seed memory stubs and ops `AGENTS.md`; compose identity+context into `SOUL.md` because Hermes has no separate primary `IDENTITY.md`.
4. **Schema-validated runtime CLI/API** — `hermes config set` for model/tool/memory bindings; keep secrets in `.env` only.
5. **Tool-gated agent mutation (optional)** — HQ-driven `hermes cron` / skills / curated tools for soft gaps.
6. **Scripted commissioning dialogue** — `hermes -p baseline chat --quiet -q …` early, and/or agent-to-agent prompt later; checkpoint thin identity/context; treat as smoke proof.
7. **Evidence gate** — `SOUL.md` matches forged materialization; model binding correct; no secret plaintext in covered artifacts; record commission receipt.

**Hermes-specific rule:** materialize from the Forged Agent Definition through the Hermes adapter. Do not treat OpenClaw→Hermes import as proof of runtime neutrality. Live instance migration remains like-runtime only (Hermes→Hermes); see [§11](#migratable-instance-state).

### Implementation.B.3 Hermes provisioning mental model

Hermes provisioning mental model. Same forged **baseline** commissioning objectives as OpenClaw; runtime artifacts and degradations are Hermes-native.

Column order: **Objective → Actor → Origin → Input → Enactment → Interface → Runtime artifact → Owner**.

| Objective                                          | Actor                                                                                                | Origin                                           | Input                                                                  | Enactment                                                                       | Interface                                                      | Runtime artifact                                                | Owner                               |
| -------------------------------------------------- | ---------------------------------------------------------------------------------------------------- | ------------------------------------------------ | ---------------------------------------------------------------------- | ------------------------------------------------------------------------------- | -------------------------------------------------------------- | --------------------------------------------------------------- | ----------------------------------- |
| Provision host compute                             | HQ Human                                                                                             | HQ compute inventory / deploy request            | Instance: host id, resources                                           | Deterministic platform / deployment-provider action                             | Host/OS CLI (+ Proxmox API later)                              | —                                                              | OAW Compute                 |
| Install agent runtime                              | HQ(Provisioning scripts via runtime adapter)                                                         | Adapter provision-requirements                   | Adapter pin: Hermes version                                            | Deterministic platform / deployment-provider action                             | Runtime install                                                | hermes package                                                  | OAW Compute                 |
| Create Hermes profile / home                       | HQ(Provisioning scripts via runtime adapter)                                                         | Instance id                                      | `HERMES_HOME` / profile name                                         | Schema-validated runtime CLI/API                                                | Runtime CLI                                                    | hermes CLI (`profile`)                                        | HQ(instance binding)                |
| Start messaging gateway (when in scope)            | HQ(Provisioning scripts via runtime adapter)                                                         | Adapter provision-requirements                   | Instance: gateway bind options                                         | Deterministic platform action, then schema-validated runtime CLI/API            | Runtime CLI · Runtime API                                     | hermes CLI (`gateway`)                                        | OAW Compute                 |
| Issue runtime secrets                              | HQ(Secrets via OpenBao)                                                                              | Cast declares*requirements* only               | Forged:`secrets[]` requirements; Instance: OpenBao refs              | External secret issuance / injection only                                       | Secret injection                                               | `.env` refs only                                              | HQ(secrets)                         |
| Bind LiteLLM model                                 | HQ(Provisioning scripts via runtime adapter)                                                         | Forged: model*capability* requirements         | Instance: LiteLLM virtual model id                                     | Schema-validated runtime CLI/API                                                | Runtime CLI                                                    | hermes CLI → config.yaml (`provider: custom` / base_url)     | HQ(instance binding)                |
| Apply tool and sandbox policy                      | HQ(Provisioning scripts via runtime adapter)                                                         | Policies, toolboxes (semantic)                   | Forged: tool classes / sandbox posture; Instance may tighten           | Deterministic platform and/or schema-validated runtime CLI/API                  | Runtime CLI                                                    | hermes CLI (`tools` / Blank Slate) → config.yaml             | Forged Agent + HQ(policy)           |
| Pre-seed durable persona (avoid default SOUL race) | HQ(Provisioning scripts via runtime adapter)                                                         | `identity/*` + `personality/*`               | Forged:`identity` + `personality` composed                         | Adapter filesystem materialization                                              | Filesystem                                                     | `$HERMES_HOME/SOUL.md`                                        | Forged Agent                        |
| Materialize behavioral principles                  | HQ(Provisioning scripts via runtime adapter)                                                         | principles / handbook excerpts                   | Forged:`principles` / `policies` (prose)                           | Adapter filesystem materialization                                              | Filesystem                                                     | SOUL.md and/or AGENTS.md                                        | Forged Agent                        |
| Materialize session operating instructions         | HQ(Provisioning scripts via runtime adapter)                                                         | session-wake / ops intent                        | Forged:`operatingInstructions` (neutral)                             | Adapter filesystem materialization                                              | Filesystem                                                     | AGENTS.md                                                       | Forged Agent                        |
| Materialize memory contract                        | HQ(Provisioning scripts via runtime adapter)                                                         | `memories/*` contracts                         | Forged:`memory` contract                                             | Adapter filesystem materialization                                              | Filesystem                                                     | `memories/MEMORY.md`                                          | Forged Agent                        |
| Bind customer user profile                         | HQ(Provisioning scripts via runtime adapter) seeds; HQ(Provisioning Agent ↔ Employee Agent) refines | Onboarding prefs                                 | Instance:`userProfile`                                               | Seed by filesystem materialization; refine by commissioning dialogue            | Filesystem · Scripted runtime chat · Agent-to-agent prompt   | `memories/USER.md`                                            | HQ(instance binding)                |
| Schedule agent habits                              | HQ(Provisioning scripts via runtime adapter)                                                         | `habits/*.json`                                | Forged:`habits[]` schedule+intent                                    | Schema-validated runtime CLI/API and/or filesystem materialization              | Runtime CLI · Filesystem                                      | hermes CLI (`cron`)                                           | Forged Agent                        |
| Map heartbeat intent to Hermes schedules           | HQ(Provisioning scripts via runtime adapter)                                                         | forged proactive/heartbeat requirements          | Forged:`habits` or `proactive.heartbeat`                           | Explicit degradation to cron/schedules if no native heartbeat file              | Runtime CLI                                                    | hermes cron jobs                                                | Forged Agent                        |
| Map event-hook intent to Hermes automations        | HQ(Provisioning scripts via runtime adapter)                                                         | forged event triggers                            | Forged: event triggers (neutral)                                       | Explicit degradation to webhook/cron/tools if unsupported natively              | Runtime CLI · Tool-gated mutation                             | hermes webhook / cron / tools                                   | Forged Agent                        |
| Install agent skills                               | HQ(Provisioning scripts via runtime adapter)                                                         | `skills/*` refs                                | Forged: locked skill set / digests                                     | Schema-validated runtime CLI/API and/or filesystem materialization              | Filesystem · Runtime CLI                                      | `$HERMES_HOME/skills/`                                        | Forged Agent                        |
| Apply runtime config                               | HQ(Provisioning scripts via runtime adapter)                                                         | adapter transforms                               | Not forged — adapter transforms                                       | Schema-validated runtime CLI/API preferred over opaque file dumps               | Runtime CLI · Filesystem                                      | hermes CLI → config.yaml                                       | HQ(runtime adapter)                 |
| Decline OpenClaw-import as materialization         | HQ(runtime adapter)                                                                                  | —                                               | —                                                                     | Omit on managed path                                                            | —                                                             | do not use`hermes claw migrate` for OAW commission            | HQ(runtime adapter)                 |
| Verify persona by commission smoke                 | HQ(Provisioning scripts) early; HQ(Provisioning Agent ↔ Employee Agent) later                       | Forged persona + binding context                 | Commission checklist + receipt                                         | Scripted commissioning dialogue                                                 | Scripted runtime chat (early) · Agent-to-agent prompt (later) | hermes CLI (`chat -q`)                                        | HQ(commissioning)                   |
| Calibrate soft preferences                         | HQ(Provisioning Agent ↔ Employee Agent)                                                             | Customer prefs / relationship                    | Instance preferences; optional memory writes                           | Scripted commissioning dialogue                                                 | Agent-to-agent prompt · Scripted runtime chat                 | `memories/USER.md` / `MEMORY.md`                            | HQ(commissioning)                   |
| Repair instance under supervision                  | HQ(Operator) + HQ(Provisioning Agent calls HQ scripting tools)                                       | —                                               | Incident record                                                        | Free-form agent self-configuration only as supervised escape hatch              | Tool-gated mutation · Agent-to-agent prompt · Filesystem     | config.yaml / SOUL.md / memories / skills                       | HQ(supervised ops)                  |
| Bind Slack channel                                 | HQ(Provisioning scripts)                                                                             | Comm requirements in forged                      | Forged: channel*requirements*; Instance: channel ids                 | Deterministic platform / provider action, then schema-validated runtime CLI/API | Host/OS / Slack APIs · Runtime CLI                            | hermes gateway / platform config                                | HQ(instance binding)                |
| Declare hello-world PABS lock                      | HQ(Provisioning scripts via runtime adapter)                                                         | PABS refs in cast                                | Forged: PABS deps resolved to**commit**; Instance: pack bindings | Record immutable intent (no install yet)                                        | —                                                             | commission/binding records                                      | Forged Agent + HQ(instance binding) |
| Acquire PABS via agent-to-agent brief              | HQ(Provisioning Agent ↔ Employee Agent)                                                             | Locked pack intent + PABS standard URL (`portableagentcommons/pabs`) | Instance: commit-locked distribution URLs                              | Scripted commissioning dialogue (prompt-primary learn-standard / learn-packs)   | Agent-to-agent prompt                                          | Employee-acquired pack tree under`HERMES_HOME` / workspace    | HQ(commissioning)                   |
| Validate PABS acquisition evidence                 | HQ(Provisioning scripts via runtime adapter) and/or HQ(Provisioning Agent calls HQ scripting tools)  | Locked pack intent                               | Expected layout + resolved commit                                      | Fail closed; human-escalate on mismatch                                         | Host/OS CLI · Runtime CLI · Tool-gated mutation              | Evidence record (rev-parse / layout / checks as spiral-defined) | HQ(commissioning)                   |
| Bind PABS datastores                               | HQ(Provisioning scripts via runtime adapter)                                                         | Playbook requirements                            | Instance: datastore / workspace binds                                  | Schema-validated runtime CLI/API and/or filesystem materialization              | Filesystem · Runtime CLI                                      | Hermes home/workspace binds · config.yaml                      | HQ(instance binding)                |
| Prove hello-world PABS playbook                    | HQ(Provisioning Agent ↔ Employee Agent) supervised by HQ validation                                 | Allowed playbooks on lock                        | Hello-world playbook id                                                | Scripted commissioning dialogue + closure enforcement                           | Agent-to-agent prompt · Tool-gated mutation                   | Playbook result + commission receipt                            | HQ(commissioning)                   |

### Implementation.B.4 Hermes pathway availability (stated)

| Interface (pathway)           | Hermes availability                                                        |
| ----------------------------- | -------------------------------------------------------------------------- |
| Host / OS CLI                 | Via HQ / OAW Compute                                               |
| Runtime install               | Available                                                                  |
| Runtime CLI                   | Strong (`setup`, `config`, `chat`, `tools`, `profile`, `cron`) |
| Runtime control API           | Dashboard/API surfaces exist; automation preference TBD                    |
| Filesystem materialization    | Primary identity`SOUL.md` under `HERMES_HOME`                          |
| Scripted runtime conversation | `hermes chat -q`                                                         |
| Agent-to-agent prompt         | Later (provisioner agent path)                                             |
| Tool-gated agent mutation     | Partial / design as needed                                                 |
| Secret injection              | `.env` / refs                                                            |

### Implementation.B.5 Hermes adapter contracts

**Present contracts:**

- **Install path:** official Hermes `install.sh` on greenfield hosts; golden-image Blank Slate baselines are optional later optimization.
- **SOUL composition:** merge forged `identity` + `context.style` + `context.principles` + `context.smokeMarker` into `$HERMES_HOME/SOUL.md` before first chat; session/ops instructions in `AGENTS.md` (`semantic-map.md` + `lib/render.py`).
- **Adapter shape:** verb-object CLI + declarative `adapter.yaml`; bindings JSON (`target`, `openbao`, `inference`, `smoke`, Hermes profile / `HERMES_HOME`). Shared SDK across adapters is **Not Implemented.** Tree: `hq/hq-tools/runtime-adapters/hermes/`.
- **claw migrate:** learning/escape aid only — never the OAW forged→Hermes materialization path.
- **Context window:** Hermes requires ≥64K; managed bindings use LiteLLM models that meet that floor.
- **Commissioning suite:** same L0–L4 suite pattern as OpenClaw; comparative operator evidence under `evidence/mvp4.8/`.
- **Degradation matrix:** `degradation-matrix.md` (heartbeat/hooks defer; Control UI degrade; claw migrate reject).
- **Neutrality stress:** `neutrality-stress.md`.
- **State stubs:** `state-export/` + `state-import/` declared; CLI exit 3.
- **Commission receipt:** `materialize-all` writes `out/receipts/receipt-*.json` (schemaVersion 0.1.1).
- **hq-host local materialize:** omit `viaSsh`; OpenBao AppRole inject + Host-alias interactive SSH via `oaw-access`.
- **Minimal tool surface:** `hermes -p <profile> tools disable --platform cli …` leaving `file` + `terminal` enabled (Blank Slate analogue when setup has no Blank Slate mode).
- **Profile create seeds SOUL:** overwrite `$HERMES_HOME/SOUL.md` after `hermes profile create` and before first chat.
- **Pinned runtime (reference host runtime-01):** Hermes Agent v0.19.0 (2026.7.20) upstream `3f9944ba`.

**Deferred (See Roadmap):**

- Concrete PABS acquisition post-condition checks on Hermes home/workspace layout (**See Roadmap (PABS).**).
- Slack / gateway platforms moving from out-of-band to pathway-governed commissioning (**See Roadmap (agent–human Slack).**).
- Whether a Hermes dashboard/TLS operator surface is required, or CLI/`doctor` remains sufficient.

### Implementation.B.6 Complete Hermes adapter sequence (bindings-driven)

Normative greenfield / rematerialize sequence for forged **baseline** on Hermes. Prefer **hq-host** with local OpenBao (omit `viaSsh`). Do **not** use `hermes claw migrate`. Twin OpenClaw sequence: [Appendix Implementation.D](#appendix-implementationd--complete-openclaw-adapter-sequence-bindings-driven). Evidence: `hq/hq-tools/runtime-adapters/hermes/evidence/mvp4.8/`.

#### Implementation.B.6.1 Prepare bindings

```bash
cd <oaw-os-root>
cp hq/hq-tools/runtime-adapters/hermes/bindings/hq-host.local.runtime-01.baseline.example.json \
   hq/hq-tools/runtime-adapters/hermes/bindings/hq-host.local.runtime-01.baseline.json
# OpenBao unsealed; Host runtime-01 works interactively via ~/.ssh/oaw-access
```

Bindings carry `target`, `openbao`, `connectivityEnactment`, `inference` (LiteLLM ≥64K model, e.g. Kimi), `hermes.profileName` / tool disables, and `smoke` message/expectSubstring. No secret values.

#### Implementation.B.6.2 Full greenfield / rematerialize (`materialize-all`)

```bash
python3 hq/hq-tools/runtime-adapters/hermes/bin/materialize.py materialize-all \
  --forged forge/ops/agents-forged/baseline/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/hermes/bindings/hq-host.local.runtime-01.baseline.json \
  --staging hq/ops/runtime/hermes/staging/baseline-runtime-01
```

`--staging` is a **label**; CLI appends `-YYYYMMDDTHHMMSSZ` and embeds `forged-agent-{stamp}.json` + `commission-suite-{stamp}.json`. Optional `--artifact-stamp` pins the stamp.

`materialize-all` order:

1. `render-staging` — compose `SOUL.md` (identity+context+suite hints) + `AGENTS.md` + `cli-plan.json` + stamped provenance copies.
2. `materialize-instance` — official `install.sh` if needed; OpenBao SSH inject; connectivity classes; Hermes profile/`HERMES_HOME`; **`hermes profile use <profile>` sticky default** (so bare `hermes chat` targets the commissioned instance); LiteLLM custom endpoint into `.env`/config; tools disable (file+terminal remain); overwrite `SOUL.md`/`AGENTS.md` before chat; **forbidden:** claw migrate.
3. `validate-runtime` — `hermes doctor` (expect “All checks passed”).
4. `commission-smoke` — L0 marker.
5. `commission-suite` — L0–L3 (+ L4 file probe when file tools remain enabled).
6. Receipt under `out/receipts/` (`smokeOk`, `suiteOk`, `artifactStamp`).

#### Implementation.B.6.3 Expanded / resume sequence

```bash
STAGING=hq/ops/runtime/hermes/staging/baseline-runtime-01-20260723T225945Z  # stamped

python3 hq/hq-tools/runtime-adapters/hermes/bin/materialize.py render-staging \
  --forged forge/ops/agents-forged/baseline/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/hermes/bindings/hq-host.local.runtime-01.baseline.json \
  --staging hq/ops/runtime/hermes/staging/baseline-runtime-01

python3 hq/hq-tools/runtime-adapters/hermes/bin/materialize.py materialize-instance \
  --forged forge/ops/agents-forged/baseline/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/hermes/bindings/hq-host.local.runtime-01.baseline.json \
  --staging "$STAGING"

python3 hq/hq-tools/runtime-adapters/hermes/bin/materialize.py validate-runtime \
  --bindings hq/hq-tools/runtime-adapters/hermes/bindings/hq-host.local.runtime-01.baseline.json

python3 hq/hq-tools/runtime-adapters/hermes/bin/materialize.py commission-smoke \
  --forged forge/ops/agents-forged/baseline/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/hermes/bindings/hq-host.local.runtime-01.baseline.json

python3 hq/hq-tools/runtime-adapters/hermes/bin/materialize.py commission-suite \
  --forged forge/ops/agents-forged/baseline/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/hermes/bindings/hq-host.local.runtime-01.baseline.json \
  --out hq/hq-tools/runtime-adapters/hermes/evidence/mvp4.8/suite-hermes-runtime-01.json
```

`materialize-instance` requires an already-stamped staging directory (same rule as OpenClaw).

#### Implementation.B.6.4 Operator surface

```bash
python3 hq/hq-tools/runtime-adapters/hermes/bin/materialize.py show-operator-surface \
  --bindings hq/hq-tools/runtime-adapters/hermes/bindings/hq-host.local.runtime-01.baseline.json
```

Hermes operator surface is CLI + `hermes doctor` (Control UI degraded). Optional forge snapshot (gitignored): `python3 forge/bin/snapshot-forged.py baseline`.

---

---

# Appendix Implementation.C — Shared inference CLI sequence: model-host

Current reconstructed sequence for the shared inference gateway on **model-host** (`192.0.2.12`). It preserves the CPU-hosted `llama3.2:3b` fallback and routes `qwen2.5:7b` to the Windows GPU host from [Appendix Implementation.E](#appendix-implementatione--windows-ollama-qwen-gpu-host-cli-sequence). Run Linux commands as `agent1`. Do not paste secrets into git.

### Implementation.C.1 Install local Ollama and retain the CPU fallback in RAM

```bash
hostname; whoami; id
sudo apt-get update
sudo apt-get install -y zstd python3.12-venv
curl -fsSL https://ollama.com/install.sh | sh
ollama --version
systemctl is-active ollama
ollama pull llama3.2:3b

sudo mkdir -p /etc/systemd/system/ollama.service.d
sudo tee /etc/systemd/system/ollama.service.d/keep-alive.conf >/dev/null <<'EOF'
[Service]
Environment="OLLAMA_KEEP_ALIVE=-1"
EOF
sudo systemctl daemon-reload
sudo systemctl restart ollama

# Warm-load and verify the CPU model remains resident.
curl -s http://127.0.0.1:11434/api/generate \
  -d '{"model":"llama3.2:3b","prompt":"Reply with exactly: ok","stream":false}'
ollama ps
# Expect llama3.2:3b, 100% CPU, UNTIL Forever.
```

`OLLAMA_KEEP_ALIVE=-1` avoids the minute-scale cold start observed on the CPU host. It does not improve the approximately 8.5 token/s CPU generation rate; the Windows GPU route addresses throughput.

### Implementation.C.2 Install LiteLLM in an agent-owned virtual environment

```bash
rm -rf ~/litellm-venv
python3 -m venv ~/litellm-venv
ls -ld ~/litellm-venv
~/litellm-venv/bin/pip install -U pip 'litellm[proxy]'
~/litellm-venv/bin/litellm --version
```

Do not create `~/litellm-venv` with `sudo`; that produces a root-owned environment under the `agent1` home directory.

### Implementation.C.3 Configure two Ollama backends behind one LiteLLM endpoint

The deployed configuration exposes two OpenAI-compatible model names:

- `ollama/llama3.2:3b` → local CPU Ollama on model-host.
- `ollama/qwen2.5:7b` → native Windows Ollama on `192.0.2.133:11434`.

```bash
cat > /home/<agent-user>/litellm_config.yaml <<'EOF'
model_list:
  - model_name: ollama/llama3.2:3b
    litellm_params:
      model: ollama/llama3.2:3b
      api_base: http://127.0.0.1:11434
  - model_name: ollama/qwen2.5:7b
    litellm_params:
      model: ollama/qwen2.5:7b
      api_base: http://192.0.2.133:11434
EOF

# Prove reverse reachability before enabling the GPU route.
curl -sS --max-time 5 http://192.0.2.133:11434/api/tags
```

### Implementation.C.4 Run LiteLLM as a multi-model systemd service

```bash
sudo tee /etc/systemd/system/litellm.service >/dev/null <<'EOF'
[Unit]
Description=LiteLLM OpenAI-compatible proxy (Ollama backends)
After=network-online.target ollama.service
Wants=network-online.target
Requires=ollama.service

[Service]
Type=simple
User=agent1
Group=agent1
WorkingDirectory=/home/<agent-user>
ExecStart=/home/<agent-user>/litellm-venv/bin/litellm --config /home/<agent-user>/litellm_config.yaml --host 0.0.0.0 --port 4000
Restart=on-failure
RestartSec=3
Environment=HOME=/home/<agent-user>

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now litellm.service
systemctl is-active litellm.service
systemctl is-enabled litellm.service
curl -sS http://127.0.0.1:4000/v1/models
```

Smoke each route independently:

```bash
curl -sS http://127.0.0.1:4000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"ollama/llama3.2:3b","messages":[{"role":"user","content":"Reply with exactly: ok"}],"max_tokens":8}'

curl -sS http://127.0.0.1:4000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"ollama/qwen2.5:7b","messages":[{"role":"user","content":"Reply with exactly: ok"}],"max_tokens":8}'
```

**Steady-state agent-facing URL:** `http://192.0.2.12:4000/v1`. OpenClaw sees one custom LiteLLM provider; Ollama and commercial backends remain LiteLLM implementation details.

**Alias + drop_params policy (runtime neutrality):** LiteLLM publishes each route under a **canonical** id (e.g. `ollama/qwen2.5:7b`, `kimi/kimi-for-coding-highspeed`) **and** generous aliases (e.g. `qwen2.5:7b`, `kimi-for-coding-highspeed`) so agent runtimes that strip or rewrite provider prefixes still resolve. Prefer canonical ids in HQ bindings. `litellm_settings.drop_params: true` drops unsupported client params (observed: Hermes `reasoning_effort` against OpenAI-compatible Kimi). Checked-in mirror: `hq/hq-tools/secrets/litellm_config.commercial.example.yaml` (also embedded in `openbao-sync-litellm-commercial.sh`).

### Implementation.C.5 Commercial model routes via OpenBao

After OpenBao holds `secret/oaw/models/xai` and `secret/oaw/models/kimi` (Appendix H.8), sync keys into model-host and extend the LiteLLM catalog. Do **not** put API keys in OpenClaw or git.

```bash
# From hq-host (AppRole fetch → litellm.env + config + restart):
bash /path/to/openbao-sync-litellm-commercial.sh
# Checked-in helper: hq/hq-tools/secrets/openbao-sync-litellm-commercial.sh
# Config mirror (no secrets): hq/hq-tools/secrets/litellm_config.commercial.example.yaml
```

systemd on model-host must load:

```text
EnvironmentFile=-/home/<agent-user>/litellm.env
```

Published model ids (in addition to the two Ollama routes):

| Model id                           | Backend                                                        |
| ---------------------------------- | -------------------------------------------------------------- |
| `xai/grok-4`                     | xAI (`XAI_API_KEY`) — may 403 if team credits are exhausted |
| `kimi/kimi-for-coding-highspeed` | `https://api.kimi.com/coding/v1` (`KIMI_CODING_API_KEY`)   |

Smoke (use `max_tokens` ≥ 64 for Kimi — reasoning models consume budget before `content`):

```bash
curl -sS http://192.0.2.12:4000/v1/models
curl -sS http://192.0.2.12:4000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"kimi/kimi-for-coding-highspeed","messages":[{"role":"user","content":"Reply with exactly: ok"}],"max_tokens":128}'
```

Full OpenBao path: [Appendix Implementation.G.9](#implementationh9-sync-commercial-keys-into-litellm-model-host).

---

---

# Appendix Implementation.D — Complete OpenClaw adapter sequence (bindings-driven)

Current complete adapter sequence for materializing forged **baseline** (v0.3.0 + `commission-suite.json`) onto an OpenClaw agent host. Prefer running from **hq-host** (`<oaw-os-root>`) with local OpenBao (**omit `viaSsh`**). Windows workstation examples remain valid when `openbao.viaSsh` reaches hq-host. This supersedes direct edits to `~/.openclaw/openclaw.json`: configuration is CLI-first, workspace files are adapter-rendered, and all input paths are explicit.

When `openbao.enabled` is true, field SSH uses an AppRole-fetched key from OpenBao — leave `target.sshKeyPath` null. Forged `connectivity` classes are enacted during materialize (`lib/connectivity.py`). Commercial provider keys stay on LiteLLM; OpenClaw only selects LiteLLM model ids. See [Appendix Implementation.G.10](#implementationh10-adapter-openbao-ssh-inject--baseline-kimi-retarget) and [Implementation.H.11](#implementationh11-hq-connectivity-enactment-forged--agent-ssh).

**hq-host local materialize:** see [Implementation.H.13](#implementationh13-hq-host-repo-checkout--local-materialize). Differential stubs: `baseline-employee-stub` / `baseline-admin-stub`.

Forge carries recognizable thin-persona signals; `materialize-all` ends with **`commission-suite`** (L0–L3; optional L4 skipped when `toolsDeny: ["*"]`). `--staging` is a **label** — the CLI appends `-YYYYMMDDTHHMMSSZ` and embeds stamped forge/suite provenance copies. Comparative evidence: `hq/hq-tools/runtime-adapters/hermes/evidence/mvp4.8/`. Hermes twin sequence: [Appendix Implementation.B.6](#implementationb6-complete-hermes-adapter-sequence-bindings-driven).

### Implementation.D.1 Prepare local, secret-free HQ bindings

Copy the tracked example to a gitignored local bindings file. For **hq-host local** materialize, use `hq-host.local.agent-host-01.baseline.example.json` (no `viaSsh`). For **workstation** materialize, use `agent-host-02.baseline.example.json` / `agent-host-01.baseline.example.json` and set `openbao.viaSsh.sshKeyPath` to the key that reaches hq-host.

```json
{
  "target": {
    "host": "192.0.2.7",
    "sshUser": "agent1",
    "sshKeyPath": null
  },
  "openbao": {
    "enabled": true,
    "addr": "https://127.0.0.1:8200",
    "skipVerify": true,
    "roleIdFile": "/home/<agent-user>/.openbao/hq-materialize.role_id",
    "secretIdFile": "/home/<agent-user>/.openbao/hq-materialize.secret_id",
    "sshSecretPath": "secret/oaw/ssh/ops",
    "sshSecretField": "private_key"
  },
  "connectivityEnactment": {
    "sshKeyRemotePath": "/home/<agent-user>/.ssh/oaw-access",
    "sshConfigRemotePath": "/home/<agent-user>/.ssh/config",
    "peers": [
      {"alias": "agent-host-03", "host": "192.0.2.5"},
      {"alias": "agent-host-02", "host": "192.0.2.6"},
      {"alias": "agent-host-01", "host": "192.0.2.7"},
      {"alias": "hq-host", "host": "192.0.2.13"},
      {"alias": "model-host", "host": "192.0.2.12"}
    ]
  },
  "inference": {
    "baseUrl": "http://192.0.2.12:4000/v1",
    "modelId": "kimi/kimi-for-coding-highspeed",
    "models": ["ollama/qwen2.5:7b", "ollama/llama3.2:3b"],
    "compatibility": "openai",
    "apiKeyEnv": "INFERENCE_API_KEY",
    "apiKeyOptional": true
  },
  "smoke": {
    "message": "Read AGENTS.md Smoke marker. Reply with only that exact phrase. No greeting. No host or model info. No other words.",
    "expectSubstring": "OAW baseline forged-context marker"
  }
}
```

`modelId` is the default model. `models[]` adds model-picker entries and, unless `modelFallbacks` is supplied, defines the ordered fallback chain.

```bash
# hq-host preferred
cp hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.example.json \
   hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.json
```

```powershell
# Workstation alternate (set viaSsh.sshKeyPath to reach hq-host)
Copy-Item `
  "hq/hq-tools/runtime-adapters/openclaw/bindings/agent-host-01.baseline.example.json" `
  "hq/hq-tools/runtime-adapters/openclaw/bindings/agent-host-01.baseline.json"
```

### Implementation.D.2 Full greenfield materialization

Happy path — one command. OpenBao must be unsealed on hq-host. Host should be on the standard OAW host template for greenfield Caddy/OpenClaw.

```bash
cd <oaw-os-root>
python3 hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py materialize-all \
  --forged forge/ops/agents-forged/baseline/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.json \
  --staging hq/ops/runtime/openclaw/staging/baseline-agent-host-01
```

`--staging` is a **label**. The CLI resolves it to a stamped directory, e.g. `…/baseline-agent-host-01-20260723T213758Z`, and prints `artifactStamp`. Optional: `--artifact-stamp YYYYMMDDTHHMMSSZ` to pin the stamp across a resume.

`materialize-all` performs, in order:

1. `render-staging`: render `IDENTITY.md`, `SOUL.md`, `AGENTS.md` (includes commissioning-suite hints), `cli-plan.json`, plus provenance copies `forged-agent-{stamp}.json` and `commission-suite-{stamp}.json`.
2. `materialize-instance` (`apply`), which itself:
   - installs OpenClaw with `install.sh --no-prompt --no-onboard` if missing;
   - enacts forged **connectivity** classes via OpenBao ops key + `connectivityEnactment` (requires `--forged`);
   - runs greenfield `openclaw onboard` against LiteLLM if `openclaw.json` is missing;
   - copies the rendered workspace files;
   - applies the generated CLI plan (primary/fallbacks/catalog/allowlist/session pin reconcile; heartbeat `0m`; minimal tools; deny list; empty skills; gateway bind; Control UI origins; validate; gateway restart);
   - `provision-host`: install/configure Caddy (`tls internal` → `127.0.0.1:18789`). Non-interactive SSH uses `DEBIAN_FRONTEND=noninteractive` and `gpg --batch --yes --no-tty`. If `apt` holds `dpkg` locks after a template restore, wait for apt to finish and resume ([D.3](#implementationd3-expanded-primitive-sequence--resume));
   - attempt Control UI device approve only if a pending pairing already exists.
3. `validate-runtime` (`config validate`, gateway status, Caddy TLS when enabled).
4. `commission-smoke` (L0 marker echo).
5. `commission-suite` (L0–L3 hard/soft; L4 skipped when `toolsDeny` includes `*`).
6. Write a receipt under `out/receipts/` (`smokeOk`, `suiteOk`, `artifactStamp`).

The session-pin reconciliation is an adapter-managed runtime-state operation because OpenClaw persists per-session model choices in `agents/main/sessions/sessions.json`.

### Implementation.D.3 Expanded primitive sequence / resume

Use when diagnosing a phase independently, or when `materialize-all` failed after a successful render (pass the **stamped** staging path from the render output — do not re-append a stamp).

```bash
STAGING=hq/ops/runtime/openclaw/staging/baseline-agent-host-01-20260723T213758Z   # example stamped path

python3 hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py render-staging \
  --forged forge/ops/agents-forged/baseline/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.json \
  --staging hq/ops/runtime/openclaw/staging/baseline-agent-host-01
# note printed stamped path → use it below

python3 hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py install-runtime \
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.json

python3 hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py materialize-instance \
  --forged forge/ops/agents-forged/baseline/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.json \
  --staging "$STAGING"

python3 hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py validate-runtime \
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.json

python3 hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py commission-smoke \
  --forged forge/ops/agents-forged/baseline/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.json

python3 hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py commission-suite \
  --forged forge/ops/agents-forged/baseline/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.json \
  --out hq/hq-tools/runtime-adapters/hermes/evidence/mvp4.8/suite-openclaw-agent-host-01.json
```

`materialize-instance` / `apply` requires a staging directory whose final component already ends in `-YYYYMMDDTHHMMSSZ`.

### Implementation.D.4 Control UI URL and one-shot device approval

```bash
python3 hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py show-control-ui-url \
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.json
```

Open the returned HTTPS URL (accept the `tls internal` warning once). After the browser creates a pending pairing — the usual greenfield case when E.2 skipped approve — run:

```bash
python3 hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py approve-control-ui \
  --host 192.0.2.7 \
  --ssh-user agent1
```

(From a workstation, also pass `--ssh-key` to the key that reaches the agent host.)

Hard-refresh the Control UI (Ctrl+Shift+R) or open a new session after first connect.

### Implementation.D.5 Runtime verification

```bash
~/.npm-global/bin/openclaw models status
~/.npm-global/bin/openclaw config validate
~/.npm-global/bin/openclaw gateway status
~/.npm-global/bin/openclaw agent \
  --agent main \
  --session-id "baseline-cli-$(date +%s)" \
  --message "Reply with exactly: ok"
```

Expected model state with current hq-host/agent-host-01 bindings (Kimi primary):

```text
Default       : custom-192-168-168-12-4000/kimi/kimi-for-coding-highspeed
Fallbacks     : …/ollama/qwen2.5:7b, …/ollama/llama3.2:3b (order from bindings.models[])
```

**Steady-state operator console (agent-host-01):** `https://192.0.2.7/?token=<GATEWAY_TOKEN>` (Caddy TLS) → OpenClaw `127.0.0.1:18789`. **Default model path:** OpenClaw → LiteLLM `192.0.2.12:4000` → Kimi (commercial). **Local fallbacks:** same LiteLLM → Ollama routes as configured.

### Implementation.D.6 Commissioning suite alone

When the host is already materialized with forge v0.3.0 context:

```bash
python3 hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py commission-suite \
  --forged forge/ops/agents-forged/baseline/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.json \
  --out hq/hq-tools/runtime-adapters/hermes/evidence/mvp4.8/suite-openclaw-agent-host-01.json
```

Expect `suite ok=True`; L4 skipped when tools are fully denied. Suite file default: sibling `commission-suite.json` next to `--forged`.

---

---

# Appendix Implementation.E — Windows Ollama qwen GPU-host CLI sequence

Current sequence for native Windows Ollama on the shared workstation (`192.0.2.133`) with an NVIDIA RTX 3080 Ti (12 GiB VRAM). Native Windows Ollama avoids Docker/WSL overhead and uses CUDA directly. Models live on `D:\Ollama\models` (C: was space-constrained). A **NSSM** Windows service runs `ollama serve` at boot with LAN bind and a 30-minute keep-alive — do **not** rely on the tray app (it rebinds to `127.0.0.1`). Complete this appendix before enabling the qwen route in [Appendix Implementation.C](#appendix-implementationc--shared-inference-cli-sequence-model-host).

### Implementation.E.1 Install Ollama and relocate the models directory

```powershell
winget install Ollama.Ollama --accept-package-agreements --accept-source-agreements

# Stop any running instance before moving files.
Get-Process ollama, 'ollama app' -ErrorAction SilentlyContinue | Stop-Process -Force

New-Item -ItemType Directory -Force -Path 'D:\Ollama' | Out-Null
# If models were already pulled under the default path:
Move-Item -Path "$env:USERPROFILE\.ollama\models" -Destination 'D:\Ollama\models' -ErrorAction SilentlyContinue
# Or create an empty store and pull below:
New-Item -ItemType Directory -Force -Path 'D:\Ollama\models' | Out-Null

[System.Environment]::SetEnvironmentVariable('OLLAMA_MODELS', 'D:\Ollama\models', 'User')
[System.Environment]::SetEnvironmentVariable('OLLAMA_HOST', '0.0.0.0:11434', 'User')
[System.Environment]::SetEnvironmentVariable('OLLAMA_KEEP_ALIVE', '30m', 'User')
```

### Implementation.E.2 Firewall (elevated PowerShell)

```powershell
New-NetFirewallRule `
  -DisplayName 'Ollama LAN' `
  -Direction Inbound `
  -Protocol TCP `
  -LocalPort 11434 `
  -Action Allow
```

Skip if the `Ollama LAN` rule already exists.

### Implementation.E.3 Disable tray autostart and install NSSM

```powershell
Remove-ItemProperty `
  'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' `
  -Name Ollama `
  -ErrorAction SilentlyContinue

winget install NSSM.NSSM --accept-package-agreements --accept-source-agreements
# Restart the shell so `nssm` is on PATH.
```

### Implementation.E.4 Create the Ollama Windows service (elevated PowerShell)

```powershell
$ollama = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe"
nssm install Ollama $ollama serve
nssm set Ollama AppDirectory "$env:LOCALAPPDATA\Programs\Ollama"
nssm set Ollama AppEnvironmentExtra `
  "OLLAMA_HOST=0.0.0.0:11434" `
  "OLLAMA_KEEP_ALIVE=30m" `
  "OLLAMA_MODELS=D:\Ollama\models"
nssm set Ollama Start SERVICE_AUTO_START
nssm set Ollama AppStdout "D:\Ollama\ollama-service.log"
nssm set Ollama AppStderr "D:\Ollama\ollama-service.err.log"
nssm set Ollama AppRotateFiles 1
nssm set Ollama AppRotateBytes 10485760

nssm start Ollama
Start-Sleep -Seconds 3
Get-Service Ollama
netstat -ano | findstr :11434
# Expect Running and 0.0.0.0:11434 / [::]:11434 LISTENING.
```

Confirm the service logs show `OLLAMA_MODELS:D:\\Ollama\\models`, `OLLAMA_HOST:http://0.0.0.0:11434`, CUDA/3080 Ti discovery, and `Listening on [::]:11434`.

### Implementation.E.5 Pull / verify qwen and prove reverse reachability

```powershell
# Fresh shell so User env vars are visible to the CLI client:
ollama pull qwen2.5:7b
ollama list

$body = @{
  model  = 'qwen2.5:7b'
  prompt = 'Reply with exactly: ok'
  stream = $false
} | ConvertTo-Json
Invoke-RestMethod `
  -Uri 'http://127.0.0.1:11434/api/generate' `
  -Method Post `
  -ContentType 'application/json' `
  -Body $body
```

From model-host:

```bash
curl -sS --max-time 5 http://192.0.2.133:11434/api/tags
```

Expect `qwen2.5:7b` in the returned model list. Keep `192.0.2.133` stable with an address reservation; LiteLLM's `api_base` depends on it. After a workstation reboot the `Ollama` service should start automatically — no manual `ollama serve`.

### Implementation.E.6 NSSM primer (managing the Ollama service)

NSSM wraps a normal executable (`ollama.exe serve`) as a Windows service: auto-start, environment variables, log files, and restart-on-crash. There is no interactive “NSSM console” for the app — use Services / `nssm` for lifecycle, the log files for output, and the `ollama` CLI against `http://127.0.0.1:11434` for model ops. Leave the Ollama tray/desktop app closed while the service is running (both bind port `11434`; the tray often rebinds to loopback and breaks LAN access).

**Day-to-day (elevated PowerShell or Services MMC):**

```powershell
nssm status Ollama
Get-Service Ollama

nssm start Ollama
nssm stop Ollama
nssm restart Ollama

# Equivalent:
Start-Service Ollama
Stop-Service Ollama
Restart-Service Ollama
```

**GUI:** `Win+R` → `services.msc` → **Ollama** → Start / Stop / Restart / Startup type.

**NSSM GUI editor** (same service parameters):

```powershell
nssm edit Ollama
```

Tabs cover Application, Details, Log on, Environment, I/O (stdout/stderr paths), and Exit actions.

**Inspect configuration:**

```powershell
nssm get Ollama Application
nssm get Ollama AppParameters
nssm get Ollama AppEnvironmentExtra
nssm get Ollama AppDirectory
nssm get Ollama Start
```

**Logs (this setup):**

```powershell
Get-Content D:\Ollama\ollama-service.log -Tail 40
Get-Content D:\Ollama\ollama-service.err.log -Tail 40
```

Ollama often writes healthy runtime lines to the **err** log.

**Change environment / paths later:**

```powershell
nssm stop Ollama
nssm set Ollama AppEnvironmentExtra `
  "OLLAMA_HOST=0.0.0.0:11434" `
  "OLLAMA_KEEP_ALIVE=30m" `
  "OLLAMA_MODELS=D:\Ollama\models"
nssm start Ollama
```

**Remove the service** (only if abandoning this setup):

```powershell
nssm stop Ollama
nssm remove Ollama confirm
```

| Piece                              | Role                                           |
| ---------------------------------- | ---------------------------------------------- |
| `services.msc` / `Get-Service` | day-to-day start/stop                          |
| `nssm edit` / `nssm set`       | change how it runs                             |
| `D:\Ollama\*.log`                | see what Ollama is doing                       |
| Tray Ollama app                    | leave closed while the service is running      |
| `ollama` CLI                     | list/pull/generate against the running service |

---

---

# Appendix Implementation.F — Live OpenClaw model-update sequence

Sequence used to move an already materialized OpenClaw agent (examples: agent-host-02/agent-host-01) from CPU `llama3.2:3b` to GPU `qwen2.5:7b` without reinstalling OpenClaw, rerunning onboard, reprovisioning Caddy, or changing the agent's LiteLLM base URL.

### Implementation.F.1 Make the new backend available in LiteLLM first

Complete [Appendix Implementation.E](#appendix-implementatione--windows-ollama-qwen-gpu-host-cli-sequence), add the qwen route to `/home/<agent-user>/litellm_config.yaml` as shown in [Appendix Implementation.C](#appendix-implementationc--shared-inference-cli-sequence-model-host), then:

```bash
sudo systemctl restart litellm
systemctl is-active litellm
curl -sS http://127.0.0.1:4000/v1/models
curl -sS http://127.0.0.1:4000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"ollama/qwen2.5:7b","messages":[{"role":"user","content":"Reply with exactly: ok"}],"max_tokens":8}'
```

Do not update OpenClaw until this direct LiteLLM smoke succeeds.

### Implementation.F.2 Update the local HQ bindings

In gitignored `hq/hq-tools/runtime-adapters/openclaw/bindings/agent-host-02.baseline.json`:

```json
{
  "inference": {
    "baseUrl": "http://192.0.2.12:4000/v1",
    "modelId": "ollama/qwen2.5:7b",
    "models": ["ollama/llama3.2:3b"]
  }
}
```

This makes qwen the primary and model-picker default; llama remains selectable and becomes the default fallback. `modelFallbacks` may be supplied later when the picker list and fallback chain need to differ.

### Implementation.F.3 Re-render and apply only the live-instance changes

```bash
# Prefer hq-host. Label staging; note the printed stamped path for apply.
python3 hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py render-staging \
  --forged forge/ops/agents-forged/baseline/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.json \
  --staging hq/ops/runtime/openclaw/staging/baseline-agent-host-01-live

# Use the stamped directory from render output:
STAGING=hq/ops/runtime/openclaw/staging/baseline-agent-host-01-live-YYYYMMDDTHHMMSSZ

python3 hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py materialize-instance \
  --forged forge/ops/agents-forged/baseline/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.json \
  --staging "$STAGING" \
  --skip-install \
  --skip-onboard \
  --skip-host-provision \
  --skip-device-approve
```

Use the **stamped** `--staging` directory that was last rendered for that host (see [Appendix Implementation.D](#appendix-implementationd--complete-openclaw-adapter-sequence-bindings-driven)). Workstation PowerShell remains valid with `viaSsh` bindings.

Onboard originally registered only `modelId`. The update plan must therefore replace the provider catalog/allowlist so secondary models appear in the picker, and rebuild fallbacks:

```text
set_model
clear_model_fallbacks
add_model_fallback_0
set_provider_models
set_model_allowlist
sync_session_models
heartbeat_off
tools_profile
tools_deny
skills_empty
gateway_bind
control_ui_origins
config_validate
gateway_restart
```

Catalog and allowlist replacement are required so the Control UI model picker shows both models. Session reconciliation is required because dashboard/webchat sessions retain a model pin even after the global primary changes.

### Implementation.F.4 Verify the live update end to end

```bash
python3 hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py validate-runtime \
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.json

python3 hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py commission-smoke \
  --forged forge/ops/agents-forged/baseline/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.json

# Optional portability gate:
python3 hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py commission-suite \
  --forged forge/ops/agents-forged/baseline/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.json
```

On the agent host:

```bash
~/.npm-global/bin/openclaw models status
~/.npm-global/bin/openclaw agent \
  --agent main \
  --session-id "qwen-live-$(date +%s)" \
  --message "Reply with exactly: ok"
```

In Control UI, hard-refresh (Ctrl+Shift+R) or create a new session. Server config can already list both models while a stale browser session still shows only qwen. After refresh, the picker should contain qwen and llama, with qwen selected by default. Selecting llama is session-scoped; rerunning materialization reconciles sticky dashboard/webchat sessions back to the bindings primary.

---

---

# Appendix Implementation.G — OpenBao commissioning CLI sequence (hq-host)

Current sequence for standing up sandbox OpenBao on the HQ control-plane host **hq-host** (`192.0.2.13`). This is the secrets issuance plane for materialize/deploy — not a field agent host. Run Linux commands as `agent1` unless noted. **Do not paste unseal keys, root tokens, AppRole secret IDs, or payload secret values into git or chat transcripts.**

**Present:** OpenBao v2.6.0 on hq-host; AppRole + KV payloads; LiteLLM commercial sync; adapter OpenBao SSH inject; HQ connectivity enactment; hq-host local materialize on OpenClaw (agent-host-02/agent-host-01) and Hermes (runtime-01). **Remaining (Release):** Slack tokens, OpenAI Codex OAuth, memorySearch key, xAI credits.

**Related trees:** checked-in helpers under `hq/hq-tools/secrets/` (`openbao.hcl.example`, `openbao-init-unseal.sh`, `openbao-unseal-once.sh`, `openbao-enable-kv.sh`, `openbao-approle-hq-materialize.sh`, `openbao-import-agent-host-04-models-and-ssh.sh`, `openbao-sync-litellm-commercial.sh`, `litellm_config.commercial.example.yaml`, README). Adapter inject: `hq/hq-tools/runtime-adapters/openclaw/lib/openbao.py`. Host-local secrets under `~<agent-user>/.openbao/` on hq-host and `/home/<agent-user>/litellm.env` on model-host only.

### Implementation.G.0 Host and SSH prerequisites (hq-host)

Provisioned from the OAW VM template at **2 GiB RAM / 2 vCPU**, Ubuntu 24.04, user `agent1` with inbound SSH. Inventory row: `hq/ops/compute/compute-inventory.csv` (`agent_1=OPS`).

From the operator workstation (key already used for agent-host-03–agent-host-01):

```powershell
# Inbound proof
ssh -i "$env:USERPROFILE\.ssh\oaw-access" agent1@192.0.2.13 "hostname; whoami"

# Optional local alias (Host hq-host → 192.0.2.13, IdentityFile oaw-access)
```

Seed **outbound** field SSH (same private key; required so hq-host can later materialize to agent-host-02/agent-host-01):

```powershell
scp -i "$env:USERPROFILE\.ssh\oaw-access" `
  "$env:USERPROFILE\.ssh\oaw-access" `
  agent1@192.0.2.13:~/.ssh/oaw-access
```

On hq-host:

```bash
chmod 600 ~/.ssh/oaw-access
# Append Host agent-host-03/agent-host-02/agent-host-01 blocks using IdentityFile ~/.ssh/oaw-access
# (see operator SSH config on hq-host; IdentitiesOnly yes)
ssh -o BatchMode=yes agent-host-02 'hostname; whoami'   # expect agent-host-02 / agent1
ssh -o BatchMode=yes runtime-01 'hostname; whoami'  # after Hermes host is inventoried
```

### Implementation.G.1 Install OpenBao package

Official apt repo host `pkg.openbao.org` did **not** resolve from hq-host. Install the pinned GitHub `.deb` instead:

```bash
cd /tmp
curl -fsSL -o openbao_2.6.0_linux_amd64.deb \
  https://github.com/openbao/openbao/releases/download/v2.6.0/openbao_2.6.0_linux_amd64.deb
sudo DEBIAN_FRONTEND=noninteractive dpkg -i openbao_2.6.0_linux_amd64.deb
bao version
# OpenBao v2.6.0 (...), committed 2026-07-14T16:39:27Z
```

Package layout of note: `/usr/bin/bao`, `/etc/openbao/openbao.hcl`, `/usr/lib/systemd/system/openbao.service`, self-signed TLS under `/opt/openbao/tls/` (created at package setup), data dir `/opt/openbao/data`, service user `openbao`.

### Implementation.G.2 Server config (Raft + loopback TLS)

Replace `/etc/openbao/openbao.hcl` with the checked-in mirror (quotes matter — HCL strings must be quoted). Prefer Raft over the package default `file` backend (`file` is deprecated toward v2.7.0). Bind **127.0.0.1 only** so only processes on hq-host reach the API (materialize will run here).

```bash
# From workstation: copy repo example, then on hq-host:
sudo cp /path/to/openbao.hcl /etc/openbao/openbao.hcl
# Or edit in place to match hq/hq-tools/secrets/openbao.hcl.example
```

Normative content (also in `hq/hq-tools/secrets/openbao.hcl.example`):

```hcl
# OAW sandbox OpenBao on hq-host
ui = true

storage "raft" {
  path    = "/opt/openbao/data"
  node_id = "hq-host"
}

listener "tcp" {
  address       = "127.0.0.1:8200"
  tls_cert_file = "/opt/openbao/tls/tls.crt"
  tls_key_file  = "/opt/openbao/tls/tls.key"
}

api_addr     = "https://127.0.0.1:8200"
cluster_addr = "https://127.0.0.1:8201"
```

```bash
sudo mkdir -p /opt/openbao/data
sudo chown -R openbao:openbao /opt/openbao/data
sudo systemctl reset-failed openbao
sudo systemctl enable --now openbao
systemctl is-active openbao
sudo ss -lntp | grep 8200
```

Operator CLI env (self-signed localhost cert):

```bash
export BAO_ADDR=https://127.0.0.1:8200
export BAO_SKIP_VERIFY=1
bao status
# Initialized false, Sealed true, Storage Type raft — before H.3
```

`agent1` `.bashrc` was updated to export `BAO_ADDR`, `BAO_SKIP_VERIFY`, and `BAO_TOKEN` from `~/.openbao/root.token` when present.

### Implementation.G.3 Initialize (single-share POC)

POC uses **1 share / threshold 1** for operator simplicity. Production would use multi-share Shamir and split custody.

```bash
mkdir -p ~/.openbao && chmod 700 ~/.openbao
bao operator init -key-shares=1 -key-threshold=1 -format=json > ~/.openbao/init.json
chmod 600 ~/.openbao/init.json
```

**Back up `~/.openbao/init.json` offline.** It contains the unseal key and root token. Never commit it.

Helper (same outcome): `hq/hq-tools/secrets/openbao-init-unseal.sh` (strip CRLF if copied from Windows: `sed -i 's/\r$//' script.sh`).

### Implementation.G.4 Unseal

After every host reboot, OpenBao returns sealed until unsealed.

```bash
export BAO_ADDR=https://127.0.0.1:8200 BAO_SKIP_VERIFY=1
UNSEAL_KEY=$(python3 -c 'import json; print(json.load(open("/home/<agent-user>/.openbao/init.json"))["unseal_keys_b64"][0])')
bao operator unseal "$UNSEAL_KEY"
ROOT=$(python3 -c 'import json; print(json.load(open("/home/<agent-user>/.openbao/init.json"))["root_token"])')
printf '%s\n' "$ROOT" > ~/.openbao/root.token
chmod 600 ~/.openbao/root.token
export BAO_TOKEN="$ROOT"
bao status
# Sealed false, HA Mode active, Storage Type raft
```

Helper: `hq/hq-tools/secrets/openbao-unseal-once.sh`.

### Implementation.G.5 Enable KV v2

```bash
export BAO_ADDR=https://127.0.0.1:8200 BAO_SKIP_VERIFY=1
export BAO_TOKEN="$(cat ~/.openbao/root.token)"
bao secrets enable -path=secret kv-v2
bao secrets list
# expect secret/ → kv
```

Helper: `hq/hq-tools/secrets/openbao-enable-kv.sh`.

### Implementation.G.6 Steady-state checks

```bash
systemctl is-active openbao
export BAO_ADDR=https://127.0.0.1:8200 BAO_SKIP_VERIFY=1
export BAO_TOKEN="$(cat ~/.openbao/root.token)"
bao status
bao secrets list
```

| Item          | Value                                                                                                       |
| ------------- | ----------------------------------------------------------------------------------------------------------- |
| Host          | hq-host /`192.0.2.13`                                                                                   |
| API           | `https://127.0.0.1:8200` (loopback TLS)                                                                   |
| Storage       | Raft at`/opt/openbao/data`, `node_id=hq-host`                                                             |
| KV mount      | `secret/` (kv-v2)                                                                                         |
| Init material | `~<agent-user>/.openbao/init.json` + `root.token` (host-local)                                                |
| AppRole       | `hq-materialize` → policy `oaw-hq-materialize`                                                         |
| Cabinet files | `~<agent-user>/.openbao/hq-materialize.{role_id,secret_id,token}` (host-local)                                  |
| Payload paths | `secret/oaw/models/xai`, `secret/oaw/models/kimi`, `secret/oaw/models/openai`, `secret/oaw/ssh/ops` |

### Implementation.G.7 AppRole cabinet credential (`hq-materialize`)

Do not use the root token as the long-term materialize credential. Policy grants **read** on model and SSH KV paths only.

```bash
export BAO_ADDR=https://127.0.0.1:8200 BAO_SKIP_VERIFY=1
export BAO_TOKEN="$(cat ~/.openbao/root.token)"

bao policy write oaw-hq-materialize - <<'EOF'
path "secret/data/oaw/models/*" {
  capabilities = ["read"]
}
path "secret/metadata/oaw/models/*" {
  capabilities = ["read", "list"]
}
path "secret/data/oaw/ssh/ops" {
  capabilities = ["read"]
}
path "secret/metadata/oaw/ssh/ops" {
  capabilities = ["read"]
}
EOF

bao auth enable approle   # skip if already enabled
bao write auth/approle/role/hq-materialize \
  token_policies="oaw-hq-materialize" \
  token_ttl=1h \
  token_max_ttl=4h \
  secret_id_ttl=0 \
  bind_secret_id=true

bao read -format=json auth/approle/role/hq-materialize/role-id \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["data"]["role_id"])' \
  > ~/.openbao/hq-materialize.role_id
bao write -format=json -f auth/approle/role/hq-materialize/secret-id \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["data"]["secret_id"])' \
  > ~/.openbao/hq-materialize.secret_id
chmod 600 ~/.openbao/hq-materialize.role_id ~/.openbao/hq-materialize.secret_id

bao write -format=json auth/approle/login \
  role_id="$(cat ~/.openbao/hq-materialize.role_id)" \
  secret_id="$(cat ~/.openbao/hq-materialize.secret_id)" \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["auth"]["client_token"])' \
  > ~/.openbao/hq-materialize.token
chmod 600 ~/.openbao/hq-materialize.token
```

Helper: `hq/hq-tools/secrets/openbao-approle-hq-materialize.sh`.

### Implementation.G.8 Import payloads from POC Alfred (agent-host-04) + HQ SSH key

**Source of truth for commercial keys:** agent-host-04 (`192.0.2.3`) `~/.openclaw/.env` fields `XAI_API_KEY` and `KIMI_CODING_API_KEY` (POC Alfred).
**SSH key:** hq-host `~/.ssh/oaw-access` (same key used for field SSH).
Values must not appear in git, chat, or command history dumps — use the helper or pipes.

```bash
# Prefer the helper (pulls agent-host-04 .env over SSH, writes KV, proves AppRole read):
bash hq/hq-tools/secrets/openbao-import-agent-host-04-models-and-ssh.sh
# On hq-host after scp: bash /tmp/openbao-import-agent-host-04-models-and-ssh.sh
```

Manual equivalent shape (operator supplies values privately):

```bash
export BAO_ADDR=https://127.0.0.1:8200 BAO_SKIP_VERIFY=1
export BAO_TOKEN="$(cat ~/.openbao/root.token)"

bao kv put secret/oaw/models/xai api_key='…'     # from agent-host-04 XAI_API_KEY
bao kv put secret/oaw/models/kimi api_key='…'    # from agent-host-04 KIMI_CODING_API_KEY
bao kv put secret/oaw/ssh/ops \
  private_key=@~/.ssh/oaw-access \
  fingerprint="$(ssh-keygen -lf ~/.ssh/oaw-access | awk '{print $2}')" \
  source_path="/home/<agent-user>/.ssh/oaw-access" \
  note="OAW HQ ops SSH private key (oaw-access)"

# Prove AppRole can read field names / nonemptiness only:
export BAO_TOKEN="$(cat ~/.openbao/hq-materialize.token)"
bao kv get -format=json secret/oaw/models/xai   # inspect field presence; do not paste values
bao kv get -format=json secret/oaw/models/kimi
bao kv get -format=json secret/oaw/ssh/ops
```

Proven: AppRole read OK for all three paths; `private_key` length matched seeded `oaw-access`; SSH fingerprint recorded in KV metadata field `fingerprint`.

Helper: `hq/hq-tools/secrets/openbao-import-agent-host-04-models-and-ssh.sh`.

### Implementation.G.9 Sync commercial keys into LiteLLM (model-host)

hq-host AppRole-fetches OpenBao payloads and writes model-host `/home/<agent-user>/litellm.env` (mode 600) + updates `litellm_config.yaml`. systemd loads `EnvironmentFile=-/home/<agent-user>/litellm.env`.

```bash
# From hq-host (after scp helper):
bash /tmp/openbao-sync-litellm-commercial.sh
```

Checked-in config mirror (no secrets): `hq/hq-tools/secrets/litellm_config.commercial.example.yaml`.

| LiteLLM model id                   | Backend                                                        | Notes                                                                             |
| ---------------------------------- | -------------------------------------------------------------- | --------------------------------------------------------------------------------- |
| `ollama/llama3.2:3b`             | local Ollama                                                   | unchanged                                                                         |
| `ollama/qwen2.5:7b`              | Windows GPU Ollama                                             | unchanged                                                                         |
| `xai/grok-4`                     | xAI API via`XAI_API_KEY`                                     | Auth OK; 2026-07-21 smoke returned**403 credits exhausted** on the xAI team |
| `kimi/kimi-for-coding-highspeed` | `https://api.kimi.com/coding/v1` via `KIMI_CODING_API_KEY` | Smoke**HTTP 200** reply `ok`                                              |

Kimi requires `api_base` with the `/v1` suffix (`…/coding/v1`), matching direct OpenAI-compatible calls. Helper: `hq/hq-tools/secrets/openbao-sync-litellm-commercial.sh`.

### Implementation.G.10 Adapter OpenBao SSH inject + baseline Kimi retarget

Field SSH for materialize uses AppRole-fetched `secret/oaw/ssh/ops` (not a hardcoded key path in bindings). Commercial model keys stay on LiteLLM (`litellm.env`); OpenClaw only selects LiteLLM model ids.

Bindings (`openbao.enabled`; hq-host local omits `viaSsh`) are in `hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.example.json` (and agent-host-02 workstation examples with `viaSsh`). Implementation: `hq/hq-tools/runtime-adapters/openclaw/lib/openbao.py`, wired from `materialize.py` for SSH-using commands.

```bash
# From hq-host checkout. Staging label → stamped dir; apply uses the stamped path.
python3 hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py render-staging \
  --forged forge/ops/agents-forged/baseline/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.json \
  --staging hq/ops/runtime/openclaw/staging/baseline-agent-host-01

STAGING=hq/ops/runtime/openclaw/staging/baseline-agent-host-01-YYYYMMDDTHHMMSSZ  # from render output

python3 hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py materialize-instance \
  --forged forge/ops/agents-forged/baseline/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.json \
  --staging "$STAGING" \
  --skip-install --skip-onboard --skip-host-provision --skip-device-approve
# expect: SSH key: injected from OpenBao

python3 hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py commission-smoke \
  --forged forge/ops/agents-forged/baseline/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.json
```

Primary model in bindings: `kimi/kimi-for-coding-highspeed` (LiteLLM); fallbacks `ollama/qwen2.5:7b`, `ollama/llama3.2:3b`.

### Implementation.G.11 HQ connectivity enactment (forged → agent SSH)

Forge declares connectivity classes (`hq_administration`, `oaw_employee_sysadmin`). HQ maps them in `lib/connectivity.py` during `materialize-instance` / `materialize-all` (requires `--forged`):

| Class                     | Enactment on agent host                                                                                                                                                           |
| ------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `hq_administration`     | Ensure HQ ops pubkey is in`~/.ssh/authorized_keys` (inbound trust).                                                                                                             |
| `oaw_employee_sysadmin` | Install OpenBao`secret/oaw/ssh/ops` private key as `~/.ssh/oaw-access` and peer `Host` blocks from bindings `connectivityEnactment.peers` (outbound passwordless SSH). |

Peers are HQ binding knowledge (not cast/forge). Example: `agent-host-01.baseline.example.json`. Use **Host aliases** (`ssh agent-host-03`), not raw IPs, so `IdentityFile` applies.

**Reference verification:** operator restores **agent-host-01** to the standard OAW host template; `materialize-all` with OpenBao inject + connectivity; conversational smoke green; from agent-host-01 `ssh -o BatchMode=yes agent-host-03 'hostname; whoami'` → `agent-host-03` / `agent1`. Compute rollback remains an HQ operator task (not adapter). After forge enrichment, rematerialize with stamped staging and Caddy provision (non-interactive gpg); `commission-suite` ok (L4 skipped). See [Appendix Implementation.D](#appendix-implementationd--complete-openclaw-adapter-sequence-bindings-driven).

```bash
# After operator restores agent-host-01 (or chosen host) to the standard OAW host template:
python3 hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py materialize-all \
  --forged forge/ops/agents-forged/baseline/forged-agent.json \
  --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.json \
  --staging hq/ops/runtime/openclaw/staging/baseline-agent-host-01

# Expect connectivity phase + validate + smoke + suite; staging path gains -YYYYMMDDTHHMMSSZ
# From agent host: ssh -o BatchMode=yes agent-host-03 'hostname; whoami'   # passwordless
```

### Implementation.G.12 Operator gaps

- Release gaps: Slack tokens, OpenAI Codex OAuth, memorySearch key, xAI team credits.
- Next sequencing: **See Roadmap (PABS).** Preserve agent-host-01/baseline smoke + commission-suite and runtime-01 suite as regression baselines.

### Implementation.G.13 hq-host repo checkout + local materialize

Operator/HQ-script reference path. A future HQ agent will own the repo in its workspace. Checkout the OS and instance separately (`OAW_OS_ROOT` / `OAW_INSTANCE_ROOT`) on the HQ host.

Reference sequence:

1. OpenBao unsealed via `hq/hq-tools/secrets/openbao-unseal-once.sh` when sealed after reboot.
2. `materialize-all` employee-stub → agent-host-02 (template-clean OpenClaw; inbound-only connectivity).
3. `materialize-all` admin-stub → agent-host-02 (outbound sysadmin enacted; peer SSH agent-host-02→agent-host-03 ok).
4. `commission-smoke` baseline → agent-host-01 (no-regression baseline held).

**Extension:** same hq-host checkout; stamped staging; `materialize-all` / resumed `materialize-instance` on agent-host-01; `commission-suite` green on agent-host-01 and runtime-01 (see [Implementation.B.6](#implementationb6-complete-hermes-adapter-sequence-bindings-driven) and `evidence/mvp4.8/`).

Tracked examples:

- `hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-02.baseline-employee-stub.example.json`
- `hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-02.baseline-admin-stub.example.json`
- `hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.example.json`
- `hq/hq-tools/runtime-adapters/hermes/bindings/hq-host.local.runtime-01.baseline.example.json`

See the OpenClaw adapter README (hq-host local exec) and Hermes README proven path.

**Known OpenClaw quirk (documented, not blocking):** Control UI model switch works; agent chat self-report of current model can conflate config primary with session pin. Trust UI / latency / CLI meta.

---
