#!/usr/bin/env bash
# MVP3.3: import xAI/Kimi from agent-host-04 and HQ SSH key into OpenBao. Never echoes values.
set -euo pipefail
export BAO_ADDR=https://127.0.0.1:8200
export BAO_SKIP_VERIFY=1
export BAO_TOKEN="$(cat /home/<agent-user>/.openbao/root.token)"

OC01_HOST="${OC01_HOST:-agent-host-04}"
SSH_KEY_SRC="${SSH_KEY_SRC:-/home/<agent-user>/.ssh/oaw-access}"

# --- Pull API key *names* first, then values via SSH into bao kv put ---
# Values travel only through pipes; not written to the terminal.
TMPDIR=$(mktemp -d)
trap 'rm -rf "${TMPDIR}"' EXIT
chmod 700 "${TMPDIR}"

ssh -o BatchMode=yes "${OC01_HOST}" 'cat ~/.openclaw/.env' > "${TMPDIR}/agent-host-04.env"
chmod 600 "${TMPDIR}/agent-host-04.env"

python3 - <<'PY' "${TMPDIR}/agent-host-04.env" "${TMPDIR}"
import sys
env_path, out_dir = sys.argv[1], sys.argv[2]
wanted = {"XAI_API_KEY": "xai", "KIMI_CODING_API_KEY": "kimi"}
optional = {"OPENAI_API_KEY": "openai"}
found = {}
for line in open(env_path, encoding="utf-8", errors="replace"):
    line = line.strip()
    if not line or line.startswith("#") or "=" not in line:
        continue
    k, _, v = line.partition("=")
    k = k.strip()
    v = v.strip().strip('"').strip("'")
    if k in wanted or k in optional:
        if v:
            found[k] = v
missing = [k for k in wanted if k not in found]
if missing:
    raise SystemExit(f"MISSING_KEYS {missing}")
shorts = []
for env_name, short in {**wanted, **optional}.items():
    if env_name not in found:
        continue
    path = f"{out_dir}/{short}.key"
    open(path, "w", encoding="utf-8").write(found[env_name])
    shorts.append(short)
print("PARSED", ",".join(sorted(shorts)))
PY

for short in xai kimi openai; do
  KEY_FILE="${TMPDIR}/${short}.key"
  if [[ ! -s "${KEY_FILE}" ]]; then
    echo "SKIP secret/oaw/models/${short} (not present in agent-host-04 .env)"
    continue
  fi
  VAL=$(cat "${KEY_FILE}")
  bao kv put "secret/oaw/models/${short}" api_key="${VAL}" >/dev/null
  unset VAL
  echo "IMPORTED secret/oaw/models/${short} field=api_key"
done

# --- HQ ops SSH private key ---
test -s "${SSH_KEY_SRC}"
# Store as private_key field; also record fingerprint for audit without exposing key
FP=$(ssh-keygen -lf "${SSH_KEY_SRC}" | awk '{print $2}')
bao kv put secret/oaw/ssh/ops \
  private_key=@"${SSH_KEY_SRC}" \
  fingerprint="${FP}" \
  source_path="${SSH_KEY_SRC}" \
  note="Open Agent Workbench HQ ops SSH private key (oaw-access)" >/dev/null
echo "IMPORTED secret/oaw/ssh/ops fingerprint=${FP}"

# --- Prove AppRole can read (no values printed) ---
APP_TOKEN=$(
  bao write -format=json auth/approle/login \
    role_id="$(cat /home/<agent-user>/.openbao/hq-materialize.role_id)" \
    secret_id="$(cat /home/<agent-user>/.openbao/hq-materialize.secret_id)" \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["auth"]["client_token"])'
)
for path in secret/oaw/models/xai secret/oaw/models/kimi secret/oaw/ssh/ops; do
  BAO_TOKEN="${APP_TOKEN}" bao kv get -format=json "${path}" \
    | python3 -c 'import json,sys; d=json.load(sys.stdin)["data"]["data"]; print("READ_OK", sys.argv[1], "fields", sorted(d.keys()), "nonempty", {k: bool(str(v).strip()) for k,v in d.items() if k!="private_key"}, "private_key_len", (len(d.get("private_key") or "") if "private_key" in d else "n/a"))' "${path}"
done

# Deny list of unrelated path should fail
if BAO_TOKEN="${APP_TOKEN}" bao kv get secret/oaw/models/does-not-exist >/dev/null 2>&1; then
  echo UNEXPECTED_READ_OK
else
  echo DENY_OR_MISSING_OK secret/oaw/models/does-not-exist
fi

echo IMPORT_COMPLETE
