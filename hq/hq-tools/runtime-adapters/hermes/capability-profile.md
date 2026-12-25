# Hermes capability profile (adapter annex)

**Product definition:** [`docs/Open-Agent-Workbench-Product-Documentation.md`](../../../../docs/Open-Agent-Workbench-Product-Documentation.md) — Implementation → HQ → Hermes adapter.

Runtime: **Hermes Agent** (pin: v0.19.0 / 2026.7.20 — see `adapter.yaml`).
Archetype under test: **baseline** (same forge as OpenClaw MVP3).

## Pathway availability

| Pathway | Hermes MVP4 | Notes |
|---------|-------------|--------|
| Host / OS CLI | Via HQ compute | Operator provisions runtime-01/02 |
| Runtime install | Available | Official `install.sh` only |
| Runtime CLI | Strong | `config set`, `tools`, `profile`, `doctor`, `chat -q` |
| Runtime control API / dashboard | Optional polish | Not an MVP4 exit criterion |
| Filesystem materialization | Primary | `$HERMES_HOME/SOUL.md`, `AGENTS.md` |
| Scripted runtime conversation | Available | `hermes -p <profile> chat --quiet -q …` |
| Secret injection | `.env` via CLI | OpenBao for field SSH; inference key env at apply |
| OpenClaw import | **Forbidden** | `hermes claw migrate` never on managed path |

## Forged feature support

| Forged / compatibility feature | Support | Enactment |
|--------------------------------|---------|-----------|
| `identity` + `context` (style, principles, smokeMarker) | Full | Compose into `SOUL.md` |
| Session / ops instructions | Full | `AGENTS.md` |
| `intelligence` (fidelity class) | HQ binding | LiteLLM custom endpoint in bindings |
| `connectivity` classes | Full (host-level) | Reuse MVP3 OpenBao SSH enactment |
| `persistent_workspace` | Full | Hermes profile `HERMES_HOME` |
| `scripted_chat` | Full | `chat -q` |
| `config_file_materialization` | Full | `config.yaml` via CLI + filesystem SOUL/AGENTS |
| `env_or_secretref_injection` | Full | Profile `.env`; no secrets in staging |
| `operator_web_ui` | **Not provided** | No OpenClaw-equivalent Control UI |
| `operator_cli` | **Provided** | CLI + `hermes doctor` |
| Heartbeat / OpenClaw hooks | Reject / later | No native heartbeat file; cron mapping deferred MVP4.5 |
| Like-runtime state export/import | Stub later | MVP4.6 → normative R4 |

## Minimal tool surface

MVP4 thin smoke uses `hermes tools disable --platform cli` with **all** toolsets disabled including **file** + **terminal** (OpenClaw `toolsDeny:*` analogue). Small models (e.g. qwen2.5:7b) otherwise emit tool JSON as chat. Interactive Blank Slate is not available in non-TTY `setup --non-interactive`.

See also `degradation-matrix.md` and `neutrality-stress.md`.

## Model binding constraint

Hermes expects **≥64K** context. Bind LiteLLM virtual models that meet that floor (spike used `kimi/kimi-for-coding-highspeed`). Do not assume tiny OpenClaw plumbing models work.
