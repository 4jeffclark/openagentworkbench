#!/usr/bin/env bash
# MVP3.3: init/unseal OpenBao on hq-host. Writes secrets to agent1 home only.
set -euo pipefail

export BAO_ADDR="${BAO_ADDR:-https://127.0.0.1:8200}"
export BAO_SKIP_VERIFY="${BAO_SKIP_VERIFY:-1}"

INIT_DIR="${HOME}/.openbao"
INIT_FILE="${INIT_DIR}/init.json"
mkdir -p "${INIT_DIR}"
chmod 700 "${INIT_DIR}"

if [[ -f "${INIT_FILE}" ]]; then
  echo "INIT_FILE_EXISTS ${INIT_FILE}"
else
  if bao status 2>/dev/null | grep -q "Initialized.*true"; then
    echo "ALREADY_INITIALIZED_NO_LOCAL_FILE"
    exit 1
  fi
  bao operator init -key-shares=1 -key-threshold=1 -format=json > "${INIT_FILE}"
  chmod 600 "${INIT_FILE}"
  echo "INIT_WRITTEN ${INIT_FILE}"
fi

UNSEAL_KEY="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["unseal_keys_b64"][0])' "${INIT_FILE}")"
ROOT_TOKEN="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["root_token"])' "${INIT_FILE}")"

# bao status exits non-zero while sealed; always attempt unseal from init file.
bao operator unseal "${UNSEAL_KEY}" >/dev/null
echo "UNSEALED"

# Persist root token for local operator use (not for app materialize long-term)
printf '%s\n' "${ROOT_TOKEN}" > "${INIT_DIR}/root.token"
chmod 600 "${INIT_DIR}/root.token"

export BAO_TOKEN="${ROOT_TOKEN}"
bao status || true
echo "READY keys and root token are on hq-host under ${INIT_DIR} (mode 600). Back them up offline; do not commit."
