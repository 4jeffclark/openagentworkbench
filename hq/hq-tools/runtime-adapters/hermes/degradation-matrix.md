# Hermes degradation / reject matrix (adapter annex)

**Product definition:** [`docs/Open-Agent-Workbench-Product-Documentation.md`](../../../../docs/Open-Agent-Workbench-Product-Documentation.md) — Implementation → HQ → Hermes adapter.

Maps forged / compatibility expectations to Hermes behavior. Companion to `capability-profile.md`.

| Feature / expectation | Hermes MVP4 | Enactment |
|-----------------------|-------------|-----------|
| Thin identity + context smoke | **Full** | Composed `SOUL.md` + `AGENTS.md` |
| LiteLLM OpenAI-compatible inference | **Full** | `hermes config set model.*` custom endpoint |
| `hq_administration` / `oaw_employee_sysadmin` | **Full** (host) | OpenBao SSH connectivity (same as OpenClaw) |
| Secrets externalization | **Full** | Profile `.env` + OpenBao field SSH; no secrets in staging |
| `persistent_workspace` | **Full** | Hermes profile `HERMES_HOME` |
| `scripted_chat` | **Full** | `hermes chat --quiet -q` |
| `config_file_materialization` | **Full** | CLI + filesystem SOUL/AGENTS |
| `env_or_secretref_injection` | **Full** | `.env` via `hermes config set` |
| `operator_control_ui` (historical MVP4 token) | **Split (MVP5)** | Prefer forged `operator_web_ui` / `operator_cli` with `featureRequirements` (`anyOf` / `allOf` / `exactlyOneOf`). Hermes provides `operator_cli` only. |
| OpenClaw heartbeat / `HEARTBEAT.md` | **Reject / defer** | No native heartbeat file; cron mapping deferred (not required for baseline smoke) |
| OpenClaw hooks / event files | **Reject / defer** | Webhook/cron later if forged intent appears |
| OpenClaw device pairing | **N/A** | Not applicable on Hermes smoke path |
| `hermes claw migrate` (OpenClaw import) | **Reject** | Learning-only; **never** OAW commission proof |
| Like-runtime state export/import | **Stub** | MVP4.6 declare; live = Release R4 |
| Cross-runtime live state move | **Reject** | Re-materialize from forged + bindings |
| Small local models + tools | **Degrade** | Prefer ≥64K chat-capable LiteLLM routes (e.g. Kimi) for persona smoke. **Evidence 2026-07-23:** qwen2.5:7b with file/terminal enabled emitted `{}` / invented Hermes JSON persona; contaminates session. Adapter default now disables **all** toolsets including file+terminal (OpenClaw `toolsDeny:*` analogue). Fresh session required after model switch. |

## Locked rules

1. Do not add OpenClaw-only concepts to casts/forge to “fix” Hermes gaps.  
2. Do not use `hermes claw migrate` on the managed OAW path.  
3. Prefer canonical LiteLLM model ids in bindings; aliases exist for client quirks.
