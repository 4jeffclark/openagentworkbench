# HQ secrets ops — operator notes

**Product definition:** [`docs/Open-Agent-Workbench-Product-Documentation.md`](../../../docs/Open-Agent-Workbench-Product-Documentation.md) — Implementation → HQ → Secrets / Inference Catalog.  
**Authoritative reconstruction:** [Appendix Implementation.G — OpenBao commissioning CLI sequence](../../../docs/Open-Agent-Workbench-Product-Documentation.md#appendix-implementationg--openbao-commissioning-cli-sequence-hq-host).  
**Host footprints (units/install only):** instance `hq/hq-docs/reference-configs/` under `$OAW_INSTANCE_ROOT` — not a twin of this folder’s catalog/HCL/smoke mirrors; rematerialize field agents from adapters.

Example OpenBao layout uses a generic HQ host (`hq-host`), loopback HTTPS only.

## Host layout

| Path | Purpose |
|------|---------|
| `/etc/openbao/openbao.hcl` | Server config (Raft + TLS localhost:8200) |
| `hq/hq-tools/secrets/openbao.hcl.example` | Checked-in mirror of that config (no secrets) |
| `~<agent-user>/.openbao/init.json` | Init output (unseal key + root token) — **host-local, never git** |
| `~<agent-user>/.openbao/root.token` | Convenience root token for operator CLI — **host-local** |
| `~<agent-user>/.openbao/hq-materialize.{role_id,secret_id,token}` | AppRole cabinet credentials — **host-local** |

## KV paths (payloads)

| Path | Fields | Source |
|------|--------|--------|
| `secret/oaw/models/xai` | `api_key` | agent-host-04 `XAI_API_KEY` |
| `secret/oaw/models/kimi` | `api_key` | agent-host-04 `KIMI_CODING_API_KEY` |
| `secret/oaw/models/openai` | `api_key` | agent-host-04 / operator `OPENAI_API_KEY` (Chat Completions; not Codex OAuth) |
| `secret/oaw/ssh/ops` | `private_key`, `fingerprint`, … | hq-host `~/.ssh/oaw-access` |

## Helpers

| Script | Purpose |
|--------|---------|
| `openbao-init-unseal.sh` | Init (if needed) + unseal from `init.json` |
| `openbao-unseal-once.sh` | Unseal after reboot |
| `openbao-enable-kv.sh` | Enable KV v2 + bashrc `BAO_*` |
| `openbao-approle-hq-materialize.sh` | Policy + AppRole + local cabinet files |
| `openbao-sync-litellm-commercial.sh` | AppRole-fetch keys → model-host `litellm.env` + commercial `model_list` |
| `litellm_config.commercial.example.yaml` | Checked-in LiteLLM config mirror (no secrets) |

## Operator notes

- After reboot, OpenBao starts **sealed**. Unseal before AppRole login or KV reads (`openbao-unseal-once.sh`).
- `BAO_SKIP_VERIFY=1` is expected for the package self-signed cert on localhost.
- MVP3.3–MVP3.5 complete (Appendix H through H.13): adapter SSH inject, connectivity enactment, hq-host local materialize proofs. Do not put cabinet credentials or API keys in the repo.
- model-host host-local secrets: `/home/<agent-user>/litellm.env` (never git).
- **LiteLLM virtuals (MVP5.16):** prefer HQ binding `oaw/commission` — ordered **GPU qwen → Kimi → Grok**. Background health is scoped to `oaw/commission` and **must** count timeouts (do not ignore 408) so dead qwen is excluded before request time. Discrete ids / `oaw-commission` alias / ChatGPT are not background-probed. `oaw/smoke-local` is plumbing only. Complexity/Redis routing remains Release R6. Mirror: `litellm_config.commercial.example.yaml`.
- **LiteLLM alias policy:** gateway also publishes canonical ids (`ollama/qwen2.5:7b`, `kimi/kimi-for-coding-highspeed`, …) **and** generous aliases so runtimes that strip provider prefixes still resolve. `litellm_settings.drop_params: true` drops unsupported client params (e.g. Hermes `reasoning_effort`).
- Release gaps: Slack tokens, **OpenAI Codex OAuth** (separate from Chat Completions `OPENAI_API_KEY`), memorySearch key, xAI credits.
