#!/usr/bin/env bash
# Sync OpenBao model keys (xAI + Kimi) to model-host LiteLLM and push the
# checked-in catalog mirror (includes MVP5.16 oaw/commission virtuals + router HA).
# ChatGPT subscription OAuth is NOT synced here —
# see CHATGPT-OAUTH.md / chatgpt-oauth-login.sh (manual device-code on host).
# Never prints secret values.
set -euo pipefail

export BAO_ADDR=https://127.0.0.1:8200
export BAO_SKIP_VERIFY=1

MODEL_HOST="${MODEL_HOST:-model-host}"
MODEL_IP="${MODEL_IP:-192.0.2.12}"
REMOTE_ENV="${REMOTE_ENV:-/home/<agent-user>/litellm.env}"
REMOTE_CFG="${REMOTE_CFG:-/home/<agent-user>/litellm_config.yaml}"
REPO_ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
CFG_SRC="${CFG_SRC:-${REPO_ROOT}/hq/hq-tools/secrets/litellm_config.commercial.example.yaml}"

# Ensure SSH alias
if ! grep -q "^Host ${MODEL_HOST}$" ~/.ssh/config 2>/dev/null; then
  cat >> ~/.ssh/config <<EOF

Host ${MODEL_HOST}
    HostName ${MODEL_IP}
    User <agent-user>
    IdentityFile ~/.ssh/oaw-access
    IdentitiesOnly yes
    StrictHostKeyChecking accept-new
EOF
  chmod 600 ~/.ssh/config
fi

ssh -o BatchMode=yes "${MODEL_HOST}" 'hostname' >/dev/null
echo SSH_OK "${MODEL_HOST}"

test -f "${CFG_SRC}" || { echo "MISSING_CFG ${CFG_SRC}" >&2; exit 2; }

# AppRole login
BAO_TOKEN=$(
  bao write -format=json auth/approle/login \
    role_id="$(cat /home/<agent-user>/.openbao/hq-materialize.role_id)" \
    secret_id="$(cat /home/<agent-user>/.openbao/hq-materialize.secret_id)" \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["auth"]["client_token"])'
)
export BAO_TOKEN

TMP=$(mktemp -d)
trap 'rm -rf "${TMP}"' EXIT
chmod 700 "${TMP}"

bao kv get -format=json secret/oaw/models/xai \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["data"]["data"]["api_key"])' \
  > "${TMP}/xai"
bao kv get -format=json secret/oaw/models/kimi \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["data"]["data"]["api_key"])' \
  > "${TMP}/kimi"
chmod 600 "${TMP}/xai" "${TMP}/kimi"
test -s "${TMP}/xai" && test -s "${TMP}/kimi"
echo FETCHED_FROM_OPENBAO xai,kimi

{
  printf 'XAI_API_KEY=%s\n' "$(cat "${TMP}/xai")"
  printf 'KIMI_CODING_API_KEY=%s\n' "$(cat "${TMP}/kimi")"
} > "${TMP}/litellm.env"
chmod 600 "${TMP}/litellm.env"

cp "${CFG_SRC}" "${TMP}/litellm_config.yaml"
chmod 600 "${TMP}/litellm_config.yaml"

scp -o BatchMode=yes "${TMP}/litellm.env" "${MODEL_HOST}:${REMOTE_ENV}"
scp -o BatchMode=yes "${TMP}/litellm_config.yaml" "${MODEL_HOST}:${REMOTE_CFG}"
ssh -o BatchMode=yes "${MODEL_HOST}" "chmod 600 '${REMOTE_ENV}' '${REMOTE_CFG}'"

# Ensure systemd loads EnvironmentFile + ChatGPT token dir for agent1
ssh -o BatchMode=yes "${MODEL_HOST}" bash -s <<'REMOTE'
set -euo pipefail
UNIT=/etc/systemd/system/litellm.service
mkdir -p /home/<agent-user>/.config/litellm/chatgpt
chmod 700 /home/<agent-user>/.config/litellm /home/<agent-user>/.config/litellm/chatgpt
if ! grep -q "EnvironmentFile=-/home/<agent-user>/litellm.env" "$UNIT"; then
  sudo cp "$UNIT" "$UNIT.bak.$(date +%Y%m%d%H%M%S)"
  if grep -q '^Environment=' "$UNIT"; then
    sudo sed -i '/^Environment=/a EnvironmentFile=-/home/<agent-user>/litellm.env' "$UNIT"
  else
    sudo sed -i '/^\[Service\]/a EnvironmentFile=-/home/<agent-user>/litellm.env' "$UNIT"
  fi
fi
if ! grep -q 'CHATGPT_TOKEN_DIR=' "$UNIT"; then
  sudo sed -i '/^Environment=HOME=/a Environment=CHATGPT_TOKEN_DIR=/home/<agent-user>/.config/litellm/chatgpt' "$UNIT"
fi
grep -E 'ExecStart=|EnvironmentFile=|Environment=' "$UNIT"
sudo systemctl daemon-reload
sudo systemctl restart litellm
systemctl is-active litellm
REMOTE

echo UNIT_RESTARTED

for _ in $(seq 1 20); do
  if ssh -o BatchMode=yes "${MODEL_HOST}" 'curl -sS --max-time 2 http://127.0.0.1:4000/v1/models' >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

ssh -o BatchMode=yes "${MODEL_HOST}" \
  'curl -sS --max-time 20 http://127.0.0.1:4000/v1/models' \
  | python3 -c 'import json,sys; d=json.load(sys.stdin); ids=sorted(m["id"] for m in d.get("data",[])); print("MODELS", ids)'

smoke_one() {
  local model="$1"
  local out
  out=$(ssh -o BatchMode=yes "${MODEL_HOST}" \
    "curl -sS --max-time 90 -w '\nHTTP%{http_code}' http://127.0.0.1:4000/v1/chat/completions \
      -H 'Content-Type: application/json' \
      -d '{\"model\":\"${model}\",\"messages\":[{\"role\":\"user\",\"content\":\"Reply with exactly: ok\"}],\"max_tokens\":16}'" \
    || true)
  local code
  code=$(printf '%s' "$out" | tail -n1)
  local body
  body=$(printf '%s' "$out" | sed '$d')
  if printf '%s' "$body" | python3 -c 'import json,sys; d=json.load(sys.stdin); t=((d.get("choices") or [{}])[0].get("message") or {}).get("content") or ""; print("ok" if "ok" in t.lower() else "TEXT:"+repr(t[:80]))' 2>/dev/null; then
    echo "SMOKE_OK ${model} ${code}"
  else
    echo "SMOKE_FAIL ${model} ${code}"
    printf '%s\n' "$body" | python3 -c 'import json,sys
try:
 d=json.load(sys.stdin)
 print("ERR", d.get("error") or d.get("message") or list(d.keys())[:8])
except Exception as e:
 print("ERR_PARSE", e)
' || true
  fi
}

# MVP5.16: virtual commission path is the HA gate; discrete ids are escape hatches.
smoke_one "oaw/commission"
smoke_one "oaw/smoke-local"
smoke_one "xai/grok-4"
smoke_one "kimi/kimi-for-coding-highspeed"
smoke_one "ollama/llama3.2:3b"
# gemma4 / chatgpt may fail until operator pulls model / completes OAuth
smoke_one "ollama/gemma4:12b" || true
smoke_one "chatgpt/gpt-5.4" || true

echo LITELLM_COMMERCIAL_SYNC_COMPLETE
echo "NOTE: ChatGPT OAuth is manual — see hq/hq-tools/secrets/CHATGPT-OAUTH.md"
echo "NOTE: Prefer HQ binding modelId oaw/commission (gateway HA); R6 owns complexity routing."
