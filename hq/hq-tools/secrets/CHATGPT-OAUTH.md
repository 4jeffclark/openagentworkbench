# ChatGPT OAuth on model-host (LiteLLM) — operator notes

**Product definition:** [`docs/Open-Agent-Workbench-Product-Documentation.md`](../../../docs/Open-Agent-Workbench-Product-Documentation.md) — Implementation → HQ → Secrets / Inference Catalog.

Host-local operator notes for OAW sandbox. **Do not commit tokens.**  
Repo mirror (no secrets): `hq/hq-tools/secrets/CHATGPT-OAUTH.md` + `chatgpt-oauth-login.sh`.

## Why this exists

ChatGPT Pro/Max **subscription OAuth** is cheaper than a classic OpenAI API key for sandbox work, but less stable. LiteLLM fronts it so OpenClaw/Hermes only talk OpenAI-compatible HTTP to `http://192.0.2.12:4000/v1` with model id `chatgpt/gpt-5.4` (aliases: `gpt-5.4`, `openai/gpt-5.4`).

This is **not** OpenBao-synced. Device-code login is interactive and stays on this host.

## Layout

| Path | Role |
|------|------|
| `/home/<agent-user>/litellm_config.yaml` | Catalog (includes `chatgpt/*`) |
| `/home/<agent-user>/litellm.env` | xAI + Kimi API keys only (OpenBao sync) |
| `CHATGPT_TOKEN_DIR=/home/<agent-user>/.config/litellm/chatgpt` | systemd Environment |
| `~/.config/litellm/chatgpt/auth.json` | OAuth access + refresh tokens |
| `/home/<agent-user>/chatgpt-oauth-login.sh` | Interactive re-login helper |
| `systemd litellm.service` | `User=agent1`, binds `0.0.0.0:4000` |

Permissions: token dir `700`, `auth.json` should be `600`.

## Critical startup rule

If `chatgpt/*` is in the catalog **and** `auth.json` is missing/expired, **LiteLLM blocks systemd startup** waiting for a device code (port 4000 never opens).

Always ensure valid `auth.json` **before** restarting the unit, or temporarily remove `chatgpt/*` routes from the catalog.

## First-time / re-auth

As `agent1` on **model-host**:

```bash
# Preferred: dedicated login (prints URL + code)
bash /home/<agent-user>/chatgpt-oauth-login.sh
```

Or, if the unit is already waiting on a code:

1. Read the code from logs: `journalctl -u litellm -n 50 --no-pager | grep -A2 'device code'`
2. Browser: https://auth.openai.com/codex/device
3. Sign in with the funded ChatGPT account; enter the code
4. Wait until logs show `Application startup complete` / Uvicorn on `:4000`

Then:

```bash
chmod 600 ~/.config/litellm/chatgpt/auth.json
sudo systemctl restart litellm   # only if login was via script, not mid-startup
systemctl is-active litellm
curl -sS http://127.0.0.1:4000/v1/models | python3 -c 'import json,sys; print(sorted(m["id"] for m in json.load(sys.stdin)["data"]))'
```

Smoke:

```bash
curl -sS http://127.0.0.1:4000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"chatgpt/gpt-5.4","messages":[{"role":"user","content":"Reply with exactly: ok"}],"max_tokens":16}'
```

## Ongoing maintenance

| Symptom | What to do |
|---------|------------|
| Unit active but nothing on `:4000` | Check journal for device-code prompt; complete auth or remove chatgpt routes |
| `401` / auth errors on `chatgpt/*` | Re-run `chatgpt-oauth-login.sh`, then `sudo systemctl restart litellm` |
| Login script OK, proxy fails | Confirm `User=agent1` and `CHATGPT_TOKEN_DIR`; `chmod 600 auth.json` |
| After reboot | Tokens usually persist; if chat fails, re-auth |
| LiteLLM upgrade | Re-smoke `chatgpt/gpt-5.4`; keep `auth.json` |
| Subscription / model rename | Update catalog model id; re-auth if needed |
| Accidental `auth.json` delete | Re-auth before restarting litellm |

LiteLLM normally refreshes using the stored refresh token. Operator work is mainly **re-login when refresh fails**.

## What clients need

OpenClaw / Hermes bindings stay on LiteLLM base URL. Example:

```json
"modelId": "chatgpt/gpt-5.4"
```

No OpenClaw `openai-codex` profile. No Hermes-native OAuth.

## Related (not OAuth)

- `xai/grok-4`, `kimi/kimi-for-coding-highspeed` — OpenBao → `litellm.env` via `openbao-sync-litellm-commercial.sh` on hq-host
- Local Ollama routes — `ollama/llama3.2:3b` (CPU here), `ollama/qwen2.5:7b` + `ollama/gemma4:12b` (Windows GPU `192.0.2.133`)

## Proven once

- 2026-07-24: device code completed; `auth.json` written; LiteLLM listening `0.0.0.0:4000` with `chatgpt/gpt-5.4` in catalog.

## Host smoke

```bash
bash ~/smoke-litellm-models.sh
```

Covers all six catalog routes (stream=true aggregation). Exit 0 only if every model replies with `ok`.

## Known issue / fix (2026-07-24)

LiteLLM **1.93.0** failed Chat Completions `stream:false` for `chatgpt/gpt-5.4` with:

`ChatgptException - Unknown items in responses API response: []`

(`stream:true` worked). Root cause: ChatGPT Codex SSE sends `response.completed` with empty `output: []`; content arrives in prior `output_item.done` events.

**Mitigation applied on model-host:** install open PR branch into `~/litellm-venv` (reports as **1.95.0**), keep `auth.json`, restart `litellm`. Non-stream Chat Completions then returns content.

```bash
# already done once; re-apply only if you fall back to PyPI 1.93.0
/home/<agent-user>/litellm-venv/bin/pip install --upgrade \
  'git+https://github.com/crognlie/litellm.git@fix_chatgpt_streaming_empty_output'
sudo systemctl restart litellm
```

Until that PR merges to a PyPI release, prefer staying on the patched venv build. Smoke with `~/smoke-litellm-models.sh`.
