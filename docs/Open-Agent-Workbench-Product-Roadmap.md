# Open Agent Workbench Product Roadmap

**Purpose:** Forward-looking sequencing for Open Agent Workbench — what lands next, and what the Release spirals harden after the current operating prototype. **Normative product definition lives in** [`Open-Agent-Workbench-Product-Documentation.md`](./Open-Agent-Workbench-Product-Documentation.md) (Overview = observable behavior; Architecture = platform map; Implementation = current build + stubs). Each package should conclude with an update to the Product Documentation to reflect actual implementation.

**Repository:** [github.com/4jeffclark/openagentworkbench](https://github.com/4jeffclark/openagentworkbench) is the OAW **OS**. Operator inventory and bindings live in an **instance** repository (`OAW_INSTANCE_ROOT`; see `templates/instance/`). Portable Agent Commons standards live in [portableagentcommons](https://github.com/4jeffclark/portableagentcommons).

---

## Present platform

The current OS already delivers the Foundry → Forge → HQ lifecycle as an installable, runtime-neutral platform:

- **Foundry / Forge:** agent-agnostic casts (`oaw-employee`, `oaw-hqops`) compose into named forged archetypes (`baseline`, `hqops`) with allowed/forbidden placements.
- **Runtime adapters:** OpenClaw and Hermes as **managed** field adapters; Cursor as an **issued-seat** adapter. Official Hermes `install.sh`; `hermes claw migrate` is forbidden on the managed path.
- **HQ control plane:** placement vocabulary and mediation; `managed-infra` assumes human-preprovisioned inventory hosts; `git-kit-issued` publishes commit-locked claim kits; deploy orchestration and lineage.
- **Secrets and inference:** OpenBao issues short-lived credentials; LiteLLM virtual `oaw/commission` owns gateway HA (GPU qwen → Kimi → Grok, with CPU llama fallback). One HQ-selected virtual (or discrete id) per agent.
- **OS / instance split:** this repository is frameworks only; operator state lives in a separate instance checkout.

OS fixtures use archetype ids (`baseline`, `hqops`). **Alfred** is the product employee persona and is reserved until the PABS Gate B rebaseline below. Hypervisor (Proxmox) create/destroy remains an HQ operator task until Release R2.6.

**No-regression contract:** later packages must not regress wakeable OpenClaw/Hermes `baseline` smoke, the shared commissioning suite, secrets-clean covered paths, or gateway HA behind `oaw/commission`. If that prototype regresses, restore it before adding new scope.

---

## Next — capability, workflow, and customer path

Work happens as sequenced packages on a continuously operable prototype. Prefer parallel extraction — new schemas, adapters, and workflows alongside the live path — over big-bang cutovers. Do not add runtime-specific concepts directly to semantic casts.

### PABS — hello-world proof, then foundational persona rebaseline

Two sequenced gates. **Gate A** proves the OAW PABS integration path with hello-world on the HQ-deployed `baseline` employee (still fixture-named — not Alfred). **Gate B** is where work toward a new **Alfred** begins: rebaseline a selective, low-risk subset of foundational employee behaviors as **one or more focused PABS** packs. Gate B is not a full operational Alfred port and does not restore operational Alfred task suites.

PABS is the Portable Agent Behaviors Stack in [portableagentcommons `pabs/`](https://github.com/4jeffclark/portableagentcommons/tree/main/pabs). OAW references or consumes it; it does not vendor the standard.

**Gate A: hello-world PABS integration proof**

- Define the cross-runtime PABS interface contract and materialize it per runtime. For OpenClaw, implement **one thin PABS natural-language router/executor skill** serving all approved packs; do not wrap each pack or install each embedded PABS skill as an OpenClaw skill.
- **Declare:** Forge-lock and HQ-bind a hello-world PABS dependency to an **immutable commit** (requested ref may be a tag; lock stores resolved commit), plus the PABS standard reference.
- **Materialize / preflight:** project the thin runtime PABS interface, registry inputs, and binding policy; verify model aliases, Git/network access, packages/tools, writable storage, and playbook-required capability classes before prompted acquisition.
- **Enact:** an OAW provisioning/onboarding agent briefs the employee over an OAW agent-to-agent path to learn the PABS standard and the locked pack distribution(s) (prompt-primary acquisition; not a classical HQ filesystem installer by default). If full A2A is not yet landed, use the best available OAW agent-to-agent transport without dropping the provisioner↔employee roles.
- **Index / bind:** project discovered allowed capabilities into the runtime registry and bind datastores using the logical `{userDatastoreRoot}/{userId}/{packId}/` policy plus an ephemeral workspace where needed. Reuse established bindings; do not ask an ordinary customer to choose a path.
- **Validate:** HQ proves acquisition and projection post-conditions (layout, resolved-commit match, registry/lock coherence, binding, and additional checks fleshed out during the package). Employee self-report alone is insufficient. On mismatch: **fail closed and human-escalate**.
- Enforce PABS discovery/execution mode and closure for the hello-world path.
- **Prove:** include hello-world PABS conformance in commissioning and run the full playbook end-to-end on HQ-deployed `baseline` (OpenClaw required; Hermes conformance or explicit degradation), including all required workflows/skills/gates and output-contract/post-run verification.
- Detect and label complete, scaffold-only, degraded, and failed PABS execution; never report primary-skill-only output as complete or silently substitute stale model knowledge for a required live capability.
- Consume existing OpenBao/secret-injection patterns for any PABS-related credentials.
- Record a PABS commission receipt (pack id, resolved commit, interface/adapter version, bindings, preflight result, invoked graph/contract checks, validation outcome, degradation, and escalation if any).

**Gate B: selective foundational persona / behavior rebaseline**

Gate B starts only after Gate A is evidence-gated green. Foundational employee behavior is rebaselined through the PABS installation path rather than as runtime-shaped cast content.

- Inventory candidate foundational OAW behaviors (orientation, supervision etiquette, request/board hygiene, dual-identity boundaries, and similar low-surface employee norms). Do **not** treat the inventory as the delivery set.
- Select only behaviors that are (a) runtime-neutral when expressed as PABS, (b) low coupling to Slack/Temporal/A2A surfaces still owned by later packages, (c) proveable with complete-graph/closure checks, and (d) valuable to **Alfred’s** foundational employee posture without restoring operational task suites.
- Translate the selected subset into one or more focused PABS distributions. Keep packs PABS-native; do not flatten them into per-behavior OpenClaw skills or reintroduce runtime-specific fields into semantic casts.
- Forge-lock and HQ-bind each selected foundational PABS dependency to an immutable commit alongside hello-world; introduce/update the **Alfred** cast (and any other in-scope foundational persona cast) to declare those distributions as PABS dependencies.
- Reuse the Gate A acquire-and-prove path for each selected pack. Hello-world remains an ongoing no-regression baseline.
- Foundational persona behavior that lands here must be explainable as cast-declared PABS capability (plus thin identity/personality/context still belonging in the forged definition). Document deferred behaviors and why they remain out of this package.

**Exit:** Gate A — `baseline` acquires hello-world PABS via OAW agent-to-agent briefing against commit-locked intent; the runtime PABS interface, registry projection, and datastore binding match HQ state; preflight and HQ validation pass (or fail closed to human escalation); and the full hello-world playbook executes through the OpenClaw adapter, with Hermes conformance validated or explicit degradation documented. Gate B — a documented low-risk subset has been packaged as one or more commit-locked PABS; **Alfred** declares those packs; each selected pack acquires and proves through the same path without regressing Gate A.

### Temporal — workflow/approvals

- Operate a Temporal proof for at least one OAW lifecycle path (for example approval → deploy → commission wait) with request artifacts as declarative intent.
- Run the Temporal path alongside direct HQ commissioning without replacing the direct path.
- Expose operator-visible approval and workflow status for that path.

**Exit:** Temporal workflow/approvals run on the current stack; `baseline` conversational smoke, hello-world PABS, and selected foundational-behavior PABS baselines hold.

### A2A — agent-to-agent comms

- Integrate **A2A** as the machine-to-machine agent communication path (distinct from Slack human supervision and from MCP tool access).
- Expose A2A endpoints/capabilities through the runtime adapter path for HQ-deployed Alfred (foundational) on OpenClaw and Hermes.
- Commission a second sandbox peer agent (minimal specialist or peer persona) addressable over A2A.
- Complete an agent-comms proof: Alfred initiates at least one structured A2A request/delegation to the peer and receives a contract-shaped response.
- Record A2A exchange lineage sufficient for operator review (who called whom, intent, outcome).

**Exit:** A2A agent-comms runs on the current stack; prior smoke, PABS, and Temporal baselines hold.

### Agent–human comms (Slack via Foundry → Forge → HQ)

- Declare Slack as the human collaboration and supervisory surface (distinct from A2A machine-to-machine and MCP tool access).
- Express Slack channel/workspace requirements in cast and Forged Agent Definition material as bindings HQ must satisfy at commission time.
- Extend the Foundry → Forge → HQ commissioning workflow so HQ provisions and binds a Slack channel for the agent instance.
- Inject Slack credentials through OpenBao/secret-injection patterns (no secret values in adapter output or stored config).
- Wire HQ-deployed Alfred to the commissioned Slack channel as its primary human surface (OpenClaw required; Hermes if in scope).
- Complete an agent–human comms proof: a human converses with Alfred in the HQ-commissioned Slack channel and receives coherent responses.
- Record Slack channel binding and commission lineage on the instance (channel identity, forge/HQ request, outcome).

**Exit:** a Slack channel is commissioned through the Foundry → Forge → HQ workflow and Alfred conducts agent–human conversation on that channel. Prior baselines hold.

### Non-technical customer product (pragmatic scope)

- Ship guided intake and assistant selection on the sandbox customer path.
- Ship understandable integration authorization using Slack-mediated identity and manually approved MCP connections.
- Ship customer-defined approval rules in product language.
- Ship onboarding and capability demonstrations.
- Ship transparent activity and learning review using pragmatic operator diagnostics.
- Ship backup, restore, export, and retirement experiences within the migratable-state outline (same-runtime continuity; no cross-runtime live state move).
- Ship supervisor escalation and support workflows.
- Ship chat and web accessibility for the pilot path.
- Consume the HQ-commissioned Slack channel path as the pilot customer’s primary agent–human surface.

**Exit:** a non-technical customer can acquire and operate an assistant without interacting with the underlying stack, within the pragmatic identity/MCP/Slack/migratable-state bounds above.

---

## Release — production hardening

Release spirals begin after the operating prototype is stable and sandbox infrastructure has been **promoted to production**. They harden concerns that were intentionally deferred, in dependency order: identity/policy/secrets and customer communication surfaces → lifecycle orchestration and A2A productionization → observability → live like-runtime instance migration → trusted artifact distribution → composable/dynamic model routing.

**Discipline:** build on the promoted operating prototype; prefer parallel cutovers until parity is proven; treat an operating prototype as a first-class deliverable in every release spiral. **Policy boundary for models:** R1 defines *which models may be selected* (allowlists/locality/ZDR). R6 defines *how selection changes by task* (composable routing).

Current OpenBao secrets externalization, Temporal/A2A/Slack proofs above, and per-agent LiteLLM selection are starting points for production adoption, not throwaway spikes.

### R1 — identity, policy, secrets, and customer communication surfaces

- Adopt **Keycloak** as the identity provider for OIDC, OAuth, federation, and account management; enable WebAuthn and SCIM where required for operator and customer identity paths.
- Adopt Open Policy Agent for policy-as-code and OpenFGA for relationship authorization.
- Adopt SPIFFE/SPIRE workload identity and productionize OpenBao beyond the current secrets-externalization path.
- Connect HQ per-agent LiteLLM model allowlists to OPA-backed enforcement (including OpenRouter ZDR/provider constraints and locality gates on which models may be selected).
- Replace pragmatic identity/MCP authorization paths with platform identity and policy where those paths are in production scope.
- Enforce critical safety decisions through OPA/OpenFGA and workload identity rather than model instructions alone.
- Extend Foundry → Forge → HQ Slack channel commissioning to full customer workspace automation on production paths.
- Ship **voice** as a customer communication surface alongside Slack for the promoted customer path.

**Exit:** human and workload identity paths are platformized; model *allowance* is OPA-enforced; OpenBao is productionized; Slack provisioning is automated for production commissions; voice is available alongside Slack; newly commissioned agents remain fully operable.

### R2 — lifecycle orchestration and A2A productionization

- Productionize Temporal for approvals, deployment, retries, waits, rollback, and migration.
- Retain request artifacts as declarative intent and audit records.
- Add transactional operational state.
- Productionize **A2A** agent communication for governed multi-agent delegation on the promoted stack.
- Route **new** lifecycle requests through Temporal while keeping a direct commissioning path as fallback until parity is proven.
- Automate **hypervisor host lifecycle** (Proxmox API create/start/retire for LXC/VM) for `operator-tenant` managed field. Humans remain accountable for template baseline until this lands. Inventory add/retire may be driven from the same provider once create/retire is trusted.

**Exit:** critical lifecycle behavior no longer depends solely on model compliance or Git-folder conventions; Temporal owns long-running lifecycle execution state; A2A is production-capable for governed delegation.

### R3 — observability and evaluation

- Adopt **OpenTelemetry** as the base vocabulary for traces, metrics, and logs across HQ, runtime adapters, model gateway, and agent hosts.
- Stand up **Langfuse** above OpenTelemetry for prompt, trace, evaluation, and experiment workflows.
- Instrument commissioning, Temporal lifecycle workflows, PABS execution, and conversational sessions with correlation to privacy-safe customer/agent identifiers.
- Capture forged-agent and runtime-adapter versions, LiteLLM model/backend, tool actions, approval events, latency, cost, errors, and policy decisions in operator-visible telemetry.
- Ensure evidence-backed operational status does not rely on Temporal logs alone — HQ commissioning and lifecycle checks remain authoritative for target/source/registry coherence.
- Keep telemetry free of secret values; align retention and redaction with customer privacy and audit requirements.
- Validate that operators can diagnose a failed commission, a PABS playbook run, and a **model/gateway** failure from traces without SSH archaeology.

**Exit:** OpenTelemetry + Langfuse are the normative observability path; operators can diagnose commission, conversation, and PABS failures from telemetry; secret values do not appear in traces.

### R4 — migratable state and like-runtime live migration

- Publish the normative **Migratable Instance State Contract** (required, optional, runtime-local, non-copyable), stating that instances migrate only among like runtimes. Secrets and host-bound credentials remain **non-copyable**.
- Implement OpenClaw export/import against that contract for OpenClaw→OpenClaw continuity; implement Hermes export/import for Hermes→Hermes continuity. Do not treat unlike-runtime state packages as interchangeable.
- Reissue rather than copy secrets and workload identity, using the R1 OpenBao and SPIFFE/SPIRE paths.
- Migrate a live test agent between like-runtime hosts (OpenClaw→OpenClaw; optionally Hermes→Hermes) while preserving declared durable state, with migration evidence visible in R3 telemetry.
- Verify no duplicate authority remains after migration.
- Expose backup/restore/migration operator and customer experiences that depend on verified same-runtime continuity.
- Document cross-runtime change as re-materialization from the Forged Agent Definition plus bindings (and customer data takeaway), not as live instance-state remapping.

**Exit:** the Migratable Instance State Contract is normative, and an in-service test agent migrates OpenClaw→OpenClaw (and optionally Hermes→Hermes) with verified continuity. Hermes continues to prove *definition* portability via fresh materialization, not via OpenClaw→Hermes state import.

### R5 — trusted artifact distribution

- Define release channels for casts, forged agents, adapters, and PABS packs.
- Distribute released artifacts as OCI artifacts via ORAS.
- Generate SPDX SBOMs and SLSA provenance.
- Sign and verify releases with Sigstore.
- Enforce trusted publisher and dependency policies.
- Operate dual distribution channels: signed OCI releases for production, and unsigned Git-based channels for inner-loop development.

**Exit:** every production-deployed artifact is immutable, attributable, and verifiable.

### R6 — composable model routing

- Replace per-agent static selection with a **composable model routing** layer that selects LiteLLM virtual models / capability tiers according to task complexity, capability requirements, and policy.
- Express routing intent in the Forged Agent Definition as model capability requirements and optional routing profiles rather than hard-coded provider or endpoint bindings.
- Map task classes — open conversation, tool use, PABS playbook execution, summarization, code generation — to appropriate LiteLLM virtual model names.
- Implement complexity signals (explicit task type, playbook boundary, estimated context size, tool depth) to drive routing decisions.
- Enforce task-time routing through OPA, including locality and data-classification gates that decide whether a prompt may leave on-prem.
- Support graceful fallback when a preferred model is unavailable, overloaded, or fails quality checks (LiteLLM fallbacks across Ollama peers and OpenRouter models/providers).
- Instrument routing decisions with OpenTelemetry and Langfuse (selected LiteLLM model, backend, reason, latency, cost, outcome).
- Implement OAW-owned dynamic selection policy without OpenRouter Auto Router on governed agent paths.
- Validate dynamic routing across OpenClaw and Hermes without runtime-specific model configuration in casts.

**Exit:** the operating prototype demonstrably routes tasks through LiteLLM to Ollama and OpenRouter by complexity and policy, with audited routing decisions and no hard-coded single-model dependency in the forged definition.
