#!/usr/bin/env bash
# One-shot ChatGPT subscription OAuth login for LiteLLM on model-host.
# Run interactively as <agent-user> on the LiteLLM host. Completes device-code flow
# and writes ~/.config/litellm/chatgpt/auth.json for the systemd proxy to reuse.
set -euo pipefail

export HOME=/home/<agent-user>
export CHATGPT_TOKEN_DIR="${CHATGPT_TOKEN_DIR:-/home/<agent-user>/.config/litellm/chatgpt}"
mkdir -p "${CHATGPT_TOKEN_DIR}"
chmod 700 "${CHATGPT_TOKEN_DIR}"

# Prefer venv litellm
# shellcheck disable=SC1091
source /home/<agent-user>/litellm-venv/bin/activate

echo "Token dir: ${CHATGPT_TOKEN_DIR}"
echo "Watch for a verification URL + device code below. Complete them in your browser."
echo "Model probe: chatgpt/gpt-5.4"
echo

python - <<'PY'
import litellm

resp = litellm.completion(
    model="chatgpt/gpt-5.4",
    messages=[{"role": "user", "content": "Reply with exactly: ok"}],
    max_tokens=16,
)
text = ((resp.choices or [None])[0].message.content if resp.choices else "") or ""
print("PROBE_REPLY:", repr(text[:200]))
print("PROBE_OK" if "ok" in text.lower() else "PROBE_UNEXPECTED")
PY

echo
ls -la "${CHATGPT_TOKEN_DIR}"
echo "If PROBE_OK, restart LiteLLM: sudo systemctl restart litellm"
