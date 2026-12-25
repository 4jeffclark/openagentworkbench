#!/usr/bin/env bash
# Enable KV v2 at secret/ using root token from ~/.openbao/root.token
set -euo pipefail
export BAO_ADDR=https://127.0.0.1:8200
export BAO_SKIP_VERIFY=1
export BAO_TOKEN="$(cat /home/<agent-user>/.openbao/root.token)"

if bao secrets list -format=json | python3 -c 'import json,sys; print("secret/" in json.load(sys.stdin))' | grep -q True; then
  echo KV_ALREADY_ENABLED
else
  bao secrets enable -path=secret kv-v2
  echo KV_ENABLED
fi

# operator convenience env for interactive shells
ENV_SNIP='# Open Agent Workbench OpenBao (hq-host MVP3.3)
export BAO_ADDR=https://127.0.0.1:8200
export BAO_SKIP_VERIFY=1
if [ -f "$HOME/.openbao/root.token" ]; then
  export BAO_TOKEN="$(cat "$HOME/.openbao/root.token")"
fi
'
if ! grep -q 'BAO_ADDR=https://127.0.0.1:8200' /home/<agent-user>/.bashrc 2>/dev/null; then
  printf '\n%s\n' "$ENV_SNIP" >> /home/<agent-user>/.bashrc
  echo BASHRC_UPDATED
else
  echo BASHRC_OK
fi

bao secrets list
echo READY_FOR_APPROLE_AND_SECRET
