#!/usr/bin/env bash
# MVP3.3: enable AppRole + policy for hq-materialize. No secret values printed.
set -euo pipefail
export BAO_ADDR=https://127.0.0.1:8200
export BAO_SKIP_VERIFY=1
export BAO_TOKEN="$(cat /home/<agent-user>/.openbao/root.token)"

INIT_DIR=/home/<agent-user>/.openbao
mkdir -p "${INIT_DIR}"
chmod 700 "${INIT_DIR}"

# Policy: read KV v2 data under oaw/models and oaw/ssh
bao policy write oaw-hq-materialize - <<'EOF'
# Read model provider API keys
path "secret/data/oaw/models/*" {
  capabilities = ["read"]
}
path "secret/metadata/oaw/models/*" {
  capabilities = ["read", "list"]
}
# Read HQ ops SSH private key
path "secret/data/oaw/ssh/ops" {
  capabilities = ["read"]
}
path "secret/metadata/oaw/ssh/ops" {
  capabilities = ["read"]
}
EOF
echo POLICY_WRITTEN oaw-hq-materialize

if ! bao auth list -format=json | python3 -c 'import json,sys; print("approle/" in json.load(sys.stdin))' | grep -q True; then
  bao auth enable approle
  echo APPROLE_AUTH_ENABLED
else
  echo APPROLE_AUTH_ALREADY_ENABLED
fi

bao write auth/approle/role/hq-materialize \
  token_policies="oaw-hq-materialize" \
  token_ttl=1h \
  token_max_ttl=4h \
  secret_id_ttl=0 \
  bind_secret_id=true
echo APPROLE_ROLE_WRITTEN hq-materialize

bao read -format=json auth/approle/role/hq-materialize/role-id \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["data"]["role_id"])' \
  > "${INIT_DIR}/hq-materialize.role_id"
chmod 600 "${INIT_DIR}/hq-materialize.role_id"

bao write -format=json -f auth/approle/role/hq-materialize/secret-id \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["data"]["secret_id"])' \
  > "${INIT_DIR}/hq-materialize.secret_id"
chmod 600 "${INIT_DIR}/hq-materialize.secret_id"

# Prove login works without printing tokens/ids
LOGIN_JSON=$(bao write -format=json auth/approle/login \
  role_id="$(cat "${INIT_DIR}/hq-materialize.role_id")" \
  secret_id="$(cat "${INIT_DIR}/hq-materialize.secret_id")")
APP_TOKEN=$(printf '%s' "${LOGIN_JSON}" | python3 -c 'import json,sys; print(json.load(sys.stdin)["auth"]["client_token"])')
printf '%s\n' "${APP_TOKEN}" > "${INIT_DIR}/hq-materialize.token"
chmod 600 "${INIT_DIR}/hq-materialize.token"
echo APPROLE_LOGIN_OK
echo ROLE_ID_FILE "${INIT_DIR}/hq-materialize.role_id"
echo SECRET_ID_FILE "${INIT_DIR}/hq-materialize.secret_id"
echo TOKEN_FILE "${INIT_DIR}/hq-materialize.token"
bao token lookup -format=json 2>/dev/null | python3 -c 'import json,sys; d=json.load(sys.stdin)["data"]; print("TOKEN_POLICIES", d.get("policies")); print("TOKEN_TTL", d.get("ttl"))' || true
# lookup uses BAO_TOKEN=root still; check app token policies:
BAO_TOKEN="${APP_TOKEN}" bao token lookup -format=json | python3 -c 'import json,sys; d=json.load(sys.stdin)["data"]; print("APP_TOKEN_POLICIES", d.get("policies")); print("APP_TOKEN_TTL", d.get("ttl"))'
echo APPROLE_SETUP_COMPLETE
