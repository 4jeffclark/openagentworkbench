#!/usr/bin/env bash
# Model-matrix comparative interview (operator HQ host).
# For each LiteLLM model: pin both bindings.modelId, rematerialize agent-host-01+runtime-01
# (skip install/connectivity/host/device), then interview-agents markers+foundation.
#
# Writes ONE stamped report under $OAW_INSTANCE_ROOT/hq/ops/health-checks/ with
# Summary first, then each model's full interview transcript. By default commits
# that report and pushes to origin (report files only — never bindings).
#
# Usage (on the HQ host as <agent-user>):
#   export OAW_OS_ROOT=/path/to/openagentworkbench
#   export OAW_INSTANCE_ROOT=/path/to/oaw-instance
#   bash "$OAW_OS_ROOT/hq/hq-tools/control-plane/run-model-matrix-interview.sh"
#   MODELS='chatgpt/gpt-5.4 ollama/gemma4:12b' bash "$OAW_OS_ROOT/hq/hq-tools/control-plane/run-model-matrix-interview.sh"
#   PUSH_ORIGIN=0 bash "$OAW_OS_ROOT/hq/hq-tools/control-plane/run-model-matrix-interview.sh"
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -z "${OAW_OS_ROOT:-}" ]]; then
  if git_root="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null)"; then
    OAW_OS_ROOT="$git_root"
  else
    OAW_OS_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"
  fi
fi
ROOT="${ROOT:-$OAW_OS_ROOT}"
INSTANCE_ROOT="${OAW_INSTANCE_ROOT:-$ROOT}"
cd "$INSTANCE_ROOT"

OC_BIND="${OC_BIND:-hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.json}"
HE_BIND="${HE_BIND:-hq/hq-tools/runtime-adapters/hermes/bindings/hq-host.local.runtime-01.baseline.json}"
FORGED="${FORGED:-forge/ops/agents-forged/baseline/forged-agent.json}"
OUT_DIR="${OUT_DIR:-hq/ops/health-checks}"
RESTORE_MODEL="${RESTORE_MODEL:-kimi/kimi-for-coding-highspeed}"
PUSH_ORIGIN="${PUSH_ORIGIN:-1}"
GIT_REMOTE="${GIT_REMOTE:-origin}"
GIT_BRANCH="${GIT_BRANCH:-}"

MATRIX_STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
WORK_DIR="/tmp/oaw-matrix-${MATRIX_STAMP}"
COMBINED_MD="${OUT_DIR}/model-matrix-baseline-comparative-v1-${MATRIX_STAMP}.md"
COMBINED_JSON="${OUT_DIR}/model-matrix-baseline-comparative-v1-${MATRIX_STAMP}.json"

# Expanded catalog (local + commercial)
DEFAULT_MODELS=(
  "kimi/kimi-for-coding-highspeed"
  "xai/grok-4"
  "chatgpt/gpt-5.4"
  "ollama/qwen2.5:7b"
  "ollama/gemma4:12b"
  "ollama/llama3.2:3b"
)

if [[ -n "${MODELS:-}" ]]; then
  # shellcheck disable=SC2206
  MODEL_LIST=($MODELS)
else
  MODEL_LIST=("${DEFAULT_MODELS[@]}")
fi

FALLBACK_MODELS=(
  "ollama/gemma4:12b"
  "ollama/qwen2.5:7b"
  "ollama/llama3.2:3b"
  "kimi/kimi-for-coding-highspeed"
  "xai/grok-4"
  "chatgpt/gpt-5.4"
)

slugify() {
  echo "$1" | tr '/:' '__' | tr -cd 'A-Za-z0-9._-'
}

pin_model() {
  local model="$1"
  python3 - "$OC_BIND" "$HE_BIND" "$model" "${FALLBACK_MODELS[@]}" <<'PY'
import json, sys
from pathlib import Path
oc_path, he_path, primary, *fallbacks = sys.argv[1:]
# Keep primary first; unique fallbacks excluding primary
models = []
for m in [primary, *fallbacks]:
    if m not in models:
        models.append(m)
for path in (oc_path, he_path):
    p = Path(path)
    d = json.loads(p.read_text(encoding="utf-8"))
    d.setdefault("inference", {})
    d["inference"]["modelId"] = primary
    d["inference"]["models"] = [m for m in models if m != primary]
    p.write_text(json.dumps(d, indent=2) + "\n", encoding="utf-8")
    print(f"pinned {p.name} modelId={primary} models={d['inference']['models']}")
PY
}

rematerialize_pair() {
  local model="$1"
  local slug
  slug=$(slugify "$model")
  local stamp
  stamp=$(date -u +%Y%m%dT%H%M%SZ)
  local oc_stage="hq/ops/runtime/openclaw/staging/baseline-agent-host-01-${slug}-${stamp}"
  local he_stage="hq/ops/runtime/hermes/staging/baseline-runtime-01-${slug}-${stamp}"
  local log="/tmp/oaw-rematerialize-${slug}-${stamp}.log"

  echo
  echo "################################################################################"
  echo "# REMATERIALIZE  ${model}"
  echo "################################################################################"
  echo "detail log: ${log}"

  {
    echo "=== OpenClaw agent-host-01 @ ${model} ==="
    python3 "$OAW_OS_ROOT/hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py" render-staging \
      --forged "$FORGED" \
      --bindings "$OC_BIND" \
      --staging "$oc_stage" \
      --artifact-stamp "${stamp}"
    python3 "$OAW_OS_ROOT"/hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py materialize-instance \
      --forged "$FORGED" \
      --bindings "$OC_BIND" \
      --staging "$oc_stage" \
      --skip-install \
      --skip-onboard \
      --skip-connectivity \
      --skip-host-provision \
      --skip-device-approve
    python3 "$OAW_OS_ROOT"/hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py validate-runtime \
      --bindings "$OC_BIND"
    python3 "$OAW_OS_ROOT"/hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py commission-smoke \
      --forged "$FORGED" \
      --bindings "$OC_BIND"

    echo "=== Hermes runtime-01 @ ${model} ==="
    python3 "$OAW_OS_ROOT"/hq/hq-tools/runtime-adapters/hermes/bin/materialize.py render-staging \
      --forged "$FORGED" \
      --bindings "$HE_BIND" \
      --staging "$he_stage" \
      --artifact-stamp "${stamp}"
    python3 "$OAW_OS_ROOT"/hq/hq-tools/runtime-adapters/hermes/bin/materialize.py materialize-instance \
      --forged "$FORGED" \
      --bindings "$HE_BIND" \
      --staging "$he_stage" \
      --skip-install \
      --skip-connectivity
    python3 "$OAW_OS_ROOT"/hq/hq-tools/runtime-adapters/hermes/bin/materialize.py validate-runtime \
      --bindings "$HE_BIND"
    python3 "$OAW_OS_ROOT"/hq/hq-tools/runtime-adapters/hermes/bin/materialize.py commission-smoke \
      --forged "$FORGED" \
      --bindings "$HE_BIND"
  } >"$log" 2>&1

  echo "STATUS  rematerialize+smoke OK  (${model})"
}

# Sets LAST_MD / LAST_JSON / LAST_IV_RC. Always returns 0 if files were written.
interview_pair() {
  local model="$1"
  local slug
  slug=$(slugify "$model")
  local md="${WORK_DIR}/${slug}.md"
  local js="${WORK_DIR}/${slug}.json"
  local iv_rc=0

  echo "=== interview-agents @ ${model} -> ${md} ==="
  python3 "$OAW_OS_ROOT"/hq/hq-tools/runtime-adapters/shared/bin/interview-agents.py \
    --forged "$FORGED" \
    --agent "openclaw:agent-host-01=${OC_BIND}" \
    --agent "hermes:runtime-01=${HE_BIND}" \
    --include-host agent-host-01,runtime-01 \
    --tier markers --tier foundation \
    --out "$md" \
    --json-out "$js" || iv_rc=$?

  if [[ ! -f "$md" || ! -f "$js" ]]; then
    echo "ERROR: interview-agents did not write reports for ${model}" >&2
    LAST_MD=""
    LAST_JSON=""
    LAST_IV_RC=99
    return 1
  fi

  LAST_MD="$md"
  LAST_JSON="$js"
  LAST_IV_RC="$iv_rc"
  return 0
}

assemble_combined_report() {
  python3 - "$COMBINED_MD" "$COMBINED_JSON" "$MATRIX_STAMP" "${MODEL_ROWS[@]}" <<'PY'
import json, sys
from pathlib import Path

md_out = Path(sys.argv[1])
js_out = Path(sys.argv[2])
stamp = sys.argv[3]
# rows: result|modelId|jsonPath|note
rows_raw = sys.argv[4:]

entries = []
for raw in rows_raw:
    parts = raw.split("|", 3)
    result, model, js_path, note = parts[0], parts[1], parts[2], parts[3] if len(parts) > 3 else ""
    interview = None
    miss = []
    elapsed = None
    if js_path and Path(js_path).is_file():
        interview = json.loads(Path(js_path).read_text(encoding="utf-8"))
        summary = interview.get("summary") or {}
        miss = list(summary.get("missOrError") or [])
        elapsed = summary.get("elapsedSec")
        if result == "PASS" and summary.get("ok") is False:
            result = "FAIL"
    entries.append(
        {
            "modelId": model,
            "result": result,
            "missOrError": miss,
            "elapsedSec": elapsed,
            "note": note or None,
            "interview": interview,
        }
    )

pass_n = sum(1 for e in entries if e["result"] == "PASS")
fail_n = sum(1 for e in entries if e["result"] != "PASS")
matrix = {
    "matrixId": "baseline-comparative-v1-model-matrix",
    "schemaVersion": "0.2.0",
    "timestamp": stamp,
    "agents": ["agent-host-01/openclaw", "runtime-01/hermes"],
    "summary": {
        "pass": pass_n,
        "fail": fail_n,
        "ok": fail_n == 0,
        "results": [
            {
                "modelId": e["modelId"],
                "result": e["result"],
                "missOrError": e["missOrError"],
                "elapsedSec": e["elapsedSec"],
                "note": e["note"],
            }
            for e in entries
        ],
    },
    "models": entries,
}

lines = [
    f"# Model matrix comparative interview",
    "",
    f"Stamp `{stamp}` / script `baseline-comparative-v1` / agents agent-host-01 + runtime-01",
    "",
    "## Summary",
    "",
    f"**PASS={pass_n} FAIL={fail_n}**  overall `{'ok' if fail_n == 0 else 'FAIL'}`",
    "",
    "| Model | Result | Miss / error | Elapsed |",
    "|-------|--------|--------------|---------|",
]
for e in entries:
    miss = ", ".join(e["missOrError"]) if e["missOrError"] else ""
    elapsed = f"{e['elapsedSec']}s" if e["elapsedSec"] is not None else ""
    note = f" ({e['note']})" if e.get("note") else ""
    lines.append(
        f"| `{e['modelId']}` | **{e['result']}**{note} | {miss} | {elapsed} |"
    )
lines.extend(["", "---", ""])

for e in entries:
    lines.append(f"## {e['modelId']} — {e['result']}")
    lines.append("")
    if e.get("note"):
        lines.append(f"_Note: {e['note']}_")
        lines.append("")
    interview = e.get("interview")
    if not interview:
        lines.append("(no interview report)")
        lines.append("")
        continue
    agents = interview.get("agents") or []
    summary = interview.get("summary") or {}
    lines.append(
        f"Interview stamp `{interview.get('timestamp')}` / "
        f"elapsed {summary.get('elapsedSec')}s / "
        f"ok={summary.get('ok')} missOrError={summary.get('missOrError')}"
    )
    lines.append("")
    lines.append("Agents:")
    lines.append("")
    for a in agents:
        lines.append(
            f"- **{a['label']}** ({a['runtime']}) host `{a.get('targetHost')}` "
            f"model `{a.get('modelId') or '?'}`"
        )
    lines.append("")
    for q in interview.get("questions") or []:
        qid = q.get("id")
        theme = q.get("theme") or ""
        lines.append(f"### {qid} - {theme}")
        lines.append("")
        if q.get("message"):
            lines.append(q["message"])
        else:
            lines.append("(operator-only — not sent to agents)")
        lines.append("")
        for a in agents:
            lab = a["label"]
            runtime = a["runtime"]
            row = (q.get("agents") or {}).get(lab) or {}
            model = row.get("modelId") or a.get("modelId") or "?"
            reply = (row.get("replyText") or row.get("error") or "").strip()
            if row.get("skipped"):
                reply = row.get("skipReason") or "(skipped)"
            if not reply:
                reply = "(no reply)"
            score = row.get("score") or {}
            label = score.get("label") or ""
            lines.append(f"#### {lab} ({runtime}) `{model}` — {label}")
            lines.append("")
            lines.append("```")
            lines.append(reply)
            lines.append("```")
            lines.append("")
    lines.append("---")
    lines.append("")

md_out.parent.mkdir(parents=True, exist_ok=True)
md_out.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
js_out.write_text(json.dumps(matrix, indent=2) + "\n", encoding="utf-8")
print(f"Wrote combined MD -> {md_out}")
print(f"Wrote combined JSON -> {js_out}")
PY
}

push_report_to_origin() {
  local branch
  if [[ -n "$GIT_BRANCH" ]]; then
    branch="$GIT_BRANCH"
  else
    branch="$(git rev-parse --abbrev-ref HEAD)"
  fi

  echo
  echo "################################################################################"
  echo "# GIT PUSH  ${COMBINED_MD}"
  echo "################################################################################"

  # Report files only — never stage live bindings mutated by pin_model.
  git add -- "$COMBINED_MD" "$COMBINED_JSON"
  if git diff --cached --quiet; then
    echo "Nothing new to commit (already staged/identical)."
    return 0
  fi

  git commit -m "$(cat <<EOF
Add model-matrix interview receipt ${MATRIX_STAMP}

Single combined comparative report (summary first) for agent-host-01 + runtime-01
across the LiteLLM catalog pin/rematerialize/interview pass.
EOF
)"

  git push "$GIT_REMOTE" "HEAD:refs/heads/${branch}"
  echo "Pushed ${COMBINED_MD} (+ .json) to ${GIT_REMOTE}/${branch}"
}

echo "Model matrix stamp: ${MATRIX_STAMP}"
echo "Work dir: ${WORK_DIR}"
echo "Combined report -> ${COMBINED_MD}"
echo "Models: ${MODEL_LIST[*]}"
echo "Push to origin: ${PUSH_ORIGIN}"
mkdir -p "$OUT_DIR" "$WORK_DIR"

pass=0
fail=0
declare -a MODEL_ROWS=()
LAST_MD=""
LAST_JSON=""
LAST_IV_RC=0

for model in "${MODEL_LIST[@]}"; do
  echo
  echo "################################################################################"
  echo "# MODEL  ${model}"
  echo "################################################################################"
  pin_model "$model"

  if ! rematerialize_pair "$model"; then
    echo
    echo "################################################################################"
    echo "# MODEL RESULT  FAIL  ${model}  (rematerialize)"
    echo "################################################################################"
    MODEL_ROWS+=("FAIL|${model}||rematerialize")
    fail=$((fail + 1))
    echo "WARN: continuing after rematerialize failure on ${model}" >&2
    continue
  fi

  if ! interview_pair "$model"; then
    echo
    echo "################################################################################"
    echo "# MODEL RESULT  FAIL  ${model}  (no report)"
    echo "################################################################################"
    MODEL_ROWS+=("FAIL|${model}||interview-no-report")
    fail=$((fail + 1))
    continue
  fi

  if [[ "$LAST_IV_RC" -eq 0 ]]; then
    echo
    echo "################################################################################"
    echo "# MODEL RESULT  PASS  ${model}"
    echo "################################################################################"
    MODEL_ROWS+=("PASS|${model}|${LAST_JSON}|")
    pass=$((pass + 1))
  else
    echo
    echo "################################################################################"
    echo "# MODEL RESULT  FAIL  ${model}  (interview scoring)"
    echo "################################################################################"
    MODEL_ROWS+=("FAIL|${model}|${LAST_JSON}|")
    fail=$((fail + 1))
    echo "WARN: continuing after interview failure on ${model}" >&2
  fi
done

echo
echo "=== restore primary modelId=${RESTORE_MODEL} (bindings only; rematerialize optional) ==="
pin_model "$RESTORE_MODEL"

echo
echo "################################################################################"
echo "# ASSEMBLE COMBINED REPORT"
echo "################################################################################"
assemble_combined_report

if [[ "$PUSH_ORIGIN" == "1" ]]; then
  push_report_to_origin
else
  echo "SKIP git push (PUSH_ORIGIN=${PUSH_ORIGIN})"
fi

echo
echo "################################################################################"
echo "# MATRIX SUMMARY"
echo "################################################################################"
for row in "${MODEL_ROWS[@]}"; do
  IFS='|' read -r res mod _js note <<<"$row"
  if [[ -n "$note" ]]; then
    echo "${res} ${mod} (${note})"
  else
    echo "${res} ${mod}"
  fi
done
echo "PASS=${pass} FAIL=${fail}"
echo "Report: ${COMBINED_MD}"
[[ "$fail" -eq 0 ]]
