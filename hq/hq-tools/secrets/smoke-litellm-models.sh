#!/usr/bin/env bash
# Smoke LiteLLM on model-host (localhost:4000).
# MVP5.16: prefer OAW virtuals (gateway HA) + liveliness; discrete routes optional.
# Usage: bash ~/smoke-litellm-models.sh
#        INCLUDE_DISCRETE=1 bash ~/smoke-litellm-models.sh   # also raw six-route matrix
# Exit 0 only if required models return a reply containing "ok" (case-insensitive).
set -euo pipefail

BASE_URL="${BASE_URL:-http://127.0.0.1:4000/v1}"
TIMEOUT_SEC="${TIMEOUT_SEC:-240}"
INCLUDE_DISCRETE="${INCLUDE_DISCRETE:-0}"

# Required: virtual commission path (Kimi→Grok→llama behind one id) + local smoke.
REQUIRED_MODELS=(
  "oaw/commission"
  "oaw/smoke-local"
)

# Discrete escape hatches (interview matrix). GPU / ChatGPT may fail when off.
DISCRETE_MODELS=(
  "ollama/llama3.2:3b"
  "ollama/qwen2.5:7b"
  "ollama/gemma4:12b"
  "kimi/kimi-for-coding-highspeed"
  "xai/grok-4"
  "chatgpt/gpt-5.4"
)

pass=0
fail=0

smoke_one() {
  local model="$1"
  local required="${2:-1}"
  local tmp
  tmp=$(mktemp)
  local code
  code=$(curl -sS --max-time "${TIMEOUT_SEC}" -N -o "${tmp}" -w '%{http_code}' \
    "${BASE_URL}/chat/completions" \
    -H 'Content-Type: application/json' \
    -d "{\"model\":\"${model}\",\"messages\":[{\"role\":\"user\",\"content\":\"Reply with exactly: ok\"}],\"max_tokens\":128,\"stream\":true}" \
    || echo "000")

  local verdict="FAIL"
  local detail=""
  if [[ "${code}" == "200" ]]; then
    detail=$(python3 - "${tmp}" <<'PY'
import json, sys
path = sys.argv[1]
raw = open(path, encoding="utf-8", errors="replace").read()
parts = []
had_error = None
for line in raw.splitlines():
    line = line.strip()
    if not line.startswith("data:"):
        continue
    payload = line[5:].strip()
    if payload == "[DONE]":
        break
    try:
        d = json.loads(payload)
    except Exception:
        continue
    if isinstance(d, dict) and d.get("error"):
        err = d["error"]
        had_error = err.get("message") if isinstance(err, dict) else str(err)
        break
    for ch in (d.get("choices") or []):
        delta = ch.get("delta") or {}
        c = delta.get("content")
        if c:
            parts.append(c)
        msg = ch.get("message") or {}
        c2 = msg.get("content")
        if c2:
            parts.append(c2)
text = " ".join("".join(parts).split())
if had_error:
    print(f"stream_error:{(had_error or '')[:120]}")
elif "ok" in text.lower():
    print(f"ok:{text[:80]}")
else:
    print(f"empty_or_unexpected:{text[:80]!r}")
PY
)
    if [[ "${detail}" == ok:* ]]; then
      verdict="PASS"
    else
      verdict="FAIL"
    fi
  else
    detail=$(python3 - "${tmp}" <<'PY' 2>/dev/null || echo "http_${code}"
import json, sys
path = sys.argv[1]
raw = open(path, encoding="utf-8", errors="replace").read()
try:
    d = json.loads(raw)
    err = d.get("error") or {}
    if isinstance(err, dict):
        msg = err.get("message") or str(err)
    else:
        msg = str(err)
    print((msg or "")[:160].replace("\n", " "))
except Exception:
    print(raw[:160].replace("\n", " "))
PY
)
    detail="http_${code} ${detail}"
  fi
  rm -f "${tmp}"

  printf '%-6s %-36s %s\n' "${verdict}" "${model}" "${detail}"
  if [[ "${verdict}" == "PASS" ]]; then
    pass=$((pass + 1))
  else
    fail=$((fail + 1))
    if [[ "${required}" != "1" ]]; then
      fail=$((fail - 1))
      echo "       (optional discrete — not counted toward exit)"
    fi
  fi
}

echo "LiteLLM smoke @ ${BASE_URL} (timeout ${TIMEOUT_SEC}s, stream=true)"
echo "-----------------------------------------------------"
echo -n "LIVELINESS "
if curl -sS --max-time 5 "${BASE_URL%/v1}/health/liveliness" | grep -qi alive; then
  echo "PASS"
else
  echo "FAIL"
  fail=$((fail + 1))
fi

echo "--- required virtuals ---"
for m in "${REQUIRED_MODELS[@]}"; do
  smoke_one "${m}" 1
done

if [[ "${INCLUDE_DISCRETE}" == "1" ]]; then
  echo "--- discrete catalog (optional) ---"
  for m in "${DISCRETE_MODELS[@]}"; do
    smoke_one "${m}" 0
  done
fi

echo "-----------------------------------------------------"
echo "PASS=${pass} FAIL=${fail} (required virtuals + liveliness)"
[[ "${fail}" -eq 0 ]]
