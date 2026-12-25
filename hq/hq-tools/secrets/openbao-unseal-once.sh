#!/usr/bin/env bash
set -euo pipefail
export BAO_ADDR=https://127.0.0.1:8200
export BAO_SKIP_VERIFY=1
INIT_FILE=/home/<agent-user>/.openbao/init.json
UNSEAL_KEY=$(python3 -c 'import json; print(json.load(open("/home/<agent-user>/.openbao/init.json"))["unseal_keys_b64"][0])')
ROOT=$(python3 -c 'import json; print(json.load(open("/home/<agent-user>/.openbao/init.json"))["root_token"])')
bao operator unseal "$UNSEAL_KEY" >/dev/null
printf '%s\n' "$ROOT" > /home/<agent-user>/.openbao/root.token
chmod 600 /home/<agent-user>/.openbao/root.token /home/<agent-user>/.openbao/init.json
export BAO_TOKEN="$ROOT"
# bao status exits non-zero when sealed; after unseal should be 0
bao status || true
if bao status 2>/dev/null | grep -E 'Sealed[[:space:]]+false' >/dev/null; then
  echo UNSEAL_OK
else
  echo UNSEAL_FAILED
  bao status || true
  exit 1
fi
