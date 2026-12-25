"""Render forged agent + bindings into OpenClaw workspace files and CLI plan (no SSH)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from .common import write_json, write_text

import sys
from pathlib import Path as _Path

_SHARED = _Path(__file__).resolve().parents[2] / "shared"
_HQ_TOOLS = _Path(__file__).resolve().parents[3]
for _p in (_SHARED, _HQ_TOOLS):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import artifact_stamp as _stamps  # noqa: E402
import commission_suite as _cs  # noqa: E402
from lib.paths import instance_brand_phrase  # noqa: E402


def custom_provider_id(base_url: str) -> str:
    """OpenClaw onboard names custom providers from host:port (agent-host-03/agent-host-02 shape)."""
    parsed = urlparse(base_url)
    host = (parsed.hostname or "localhost").replace(".", "-")
    port = parsed.port
    if port is None:
        port = 443 if parsed.scheme == "https" else 80
    return f"custom-{host}-{port}"


def model_primary_ref(bindings: dict[str, Any]) -> str:
    """Fully-qualified primary model: providerId/modelId (not bare ollama/...)."""
    inf = bindings["inference"]
    if inf.get("modelPrimary"):
        return str(inf["modelPrimary"])
    return f"{custom_provider_id(inf['baseUrl'])}/{inf['modelId']}"


def qualify_model_ref(bindings: dict[str, Any], model_id: str) -> str:
    """Qualify a bare modelId with the bindings custom provider id."""
    mid = str(model_id)
    provider_id = custom_provider_id(bindings["inference"]["baseUrl"])
    if mid.startswith(f"{provider_id}/"):
        return mid
    return f"{provider_id}/{mid}"


def is_oaw_gateway_virtual(model_id: str) -> bool:
    """True when LiteLLM owns HA for this id (MVP5.16 virtuals).

    Client-side OpenClaw fallback chains must not prepend dead GPU routes
    ahead of commercial backends — gateway failover is authoritative.
    """
    mid = str(model_id).strip().lower()
    # Strip optional custom-provider qualification: custom-…/oaw/commission
    if "/" in mid:
        parts = mid.split("/")
        if len(parts) >= 2 and parts[-2] == "oaw":
            mid = f"oaw/{parts[-1]}"
        elif mid.startswith("oaw-"):
            pass
    return mid in {
        "oaw/commission",
        "oaw-commission",
        "oaw/smoke-local",
        "oaw-smoke-local",
    }


def inference_model_ids(bindings: dict[str, Any]) -> list[str]:
    """Ordered unique model ids for one custom provider: primary first, then models[]."""
    inf = bindings["inference"]
    primary = str(inf["modelId"])
    ordered: list[str] = [primary]
    for mid in inf.get("models") or []:
        mid_s = str(mid)
        if mid_s and mid_s not in ordered:
            ordered.append(mid_s)
    return ordered


def inference_fallback_refs(bindings: dict[str, Any]) -> list[str]:
    """Qualified fallback refs for OpenClaw client failover.

    MVP5.16: when primary is an OAW gateway virtual (oaw/commission), skip
    client fallbacks unless inference.modelFallbacks is set explicitly to
    other OAW virtuals. Gateway owns HA for virtuals.
    """
    inf = bindings["inference"]
    primary = str(inf["modelId"])
    if is_oaw_gateway_virtual(primary) and "modelFallbacks" not in inf:
        return []
    raw = inf.get("modelFallbacks")
    if raw is None:
        if is_oaw_gateway_virtual(primary):
            return []
        raw = inf.get("models") or []
    refs: list[str] = []
    for mid in raw:
        mid_s = str(mid)
        if not mid_s or mid_s == primary:
            continue
        ref = qualify_model_ref(bindings, mid_s)
        if ref not in refs:
            refs.append(ref)
    return refs


def provider_model_catalog_entry(model_id: str) -> dict[str, Any]:
    """Single catalog entry for models.providers.<id>.models (Control UI / picker)."""
    return {
        "id": model_id,
        "name": f"{model_id} (Custom Provider)",
        "contextWindow": 128000,
        "maxTokens": 4096,
        "input": ["text"],
        "cost": {"input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0},
        "reasoning": False,
    }


def _identity_md(forged: dict[str, Any]) -> str:
    ident = forged["identity"]
    marker = forged.get("context", {}).get("smokeMarker", "")
    lines = [
        f"# {ident['displayName']}",
        "",
        f"**Role:** {ident['role']}",
        "",
    ]
    if ident.get("summary"):
        lines.extend([ident["summary"], ""])
    if marker:
        lines.extend(
            [
                f"**Smoke marker (exact):** {marker}",
                "",
            ]
        )
    lines.extend(
        [
            f"This identity comes from {instance_brand_phrase()} forged archetype. "
            "Do not invent a different employee persona.",
            "",
        ]
    )
    lines.append(_cs.soul_suite_hints(forged))
    return "\n".join(lines)


def _soul_md(forged: dict[str, Any]) -> str:
    ctx = forged["context"]
    marker = ctx.get("smokeMarker", "")
    lines = ["# Soul / interaction style", ""]
    if ctx.get("style"):
        lines.extend([ctx["style"], ""])
    lines.append("## Principles")
    lines.append("")
    for p in ctx.get("principles", []):
        lines.append(f"- {p}")
    lines.append("")
    # Mirror Hermes: put smoke marker in SOUL (hot persona path). Without this,
    # small models conflate "smoke marker" with duty label (also an exact phrase in principles).
    if marker:
        lines.extend(
            [
                "## Smoke marker",
                "",
                f"**Smoke marker (exact):** {marker}",
                "",
                "When asked for the smoke marker or forged-context marker, "
                "reply with ONLY that exact phrase — no greeting, no host or model info.",
                "",
            ]
        )
    lines.append(_cs.soul_suite_hints(forged))
    return "\n".join(lines)


def _agents_md(forged: dict[str, Any], suite: dict[str, Any] | None = None) -> str:
    ctx = forged["context"]
    marker = ctx.get("smokeMarker", "")
    lines = [
        "# Agent rules",
        "",
        "- Always answer user messages with normal human-visible text.",
        "- Never reply with NO_REPLY, empty JSON, or tool-call JSON when the user asks a question.",
        "- Prefer short factual replies for smoke checks.",
        "- If asked for your smoke marker or forged-context marker, reply with ONLY that exact phrase — no greeting, no bullet list, no host/model dump.",
        "",
        "## Forged context",
        "",
    ]
    for p in ctx.get("principles", []):
        lines.append(f"- {p}")
    if marker:
        lines.extend(
            [
                "",
                "## Smoke marker",
                "",
                "Exact phrase (copy verbatim when asked):",
                "",
                marker,
                "",
            ]
        )
    if suite:
        lines.append(_cs.agents_suite_section(suite, forged))
    return "\n".join(lines)


def build_cli_plan(bindings: dict[str, Any]) -> list[dict[str, Any]]:
    """Ordered OpenClaw CLI enactments. No openclaw.json merge patches."""
    oc = bindings["openclaw"]
    primary = model_primary_ref(bindings)
    steps: list[dict[str, Any]] = []

    inf = bindings["inference"]
    provider_id = custom_provider_id(inf["baseUrl"])
    model_ids = inference_model_ids(bindings)
    catalog = [provider_model_catalog_entry(mid) for mid in model_ids]
    allowlist = {f"{provider_id}/{mid}": {} for mid in model_ids}

    # Must use custom-provider/modelId — bare ollama/... is treated as native Ollama.
    steps.append(
        {
            "id": "set_model",
            "argv": [
                "openclaw",
                "config",
                "set",
                "agents.defaults.model.primary",
                primary,
            ],
            "notes": (
                "Qualified primary (e.g. custom-192-168-168-12-4000/ollama/qwen2.5:7b). "
                "Bare modelId makes OpenClaw look for native Ollama auth."
            ),
        }
    )
    # Fallbacks: explicit modelFallbacks, else models[] (picker + failover chain).
    steps.append(
        {
            "id": "clear_model_fallbacks",
            "argv": ["openclaw", "models", "fallbacks", "clear"],
            "notes": "Reset before re-applying bindings fallback chain.",
        }
    )
    for idx, ref in enumerate(inference_fallback_refs(bindings)):
        steps.append(
            {
                "id": f"add_model_fallback_{idx}",
                "argv": ["openclaw", "models", "fallbacks", "add", ref],
                "notes": (
                "Ordered failover after primary. Skipped when primary is a "
                "OAW gateway virtual (oaw/commission) — LiteLLM owns HA."
            ),
            }
        )
    # Onboard only registers the then-current modelId. Model flips with --skip-onboard
    # must re-sync catalog + allowlist or Control UI keeps showing the onboard model.
    steps.append(
        {
            "id": "set_provider_models",
            "argv": [
                "openclaw",
                "config",
                "set",
                f"models.providers.{provider_id}.models",
                json.dumps(catalog),
                "--replace",
            ],
            "notes": (
                "Replace custom-provider catalog with inference.modelId + optional "
                "inference.models[] so Control UI can offer multiprovider-backed models "
                "behind one LiteLLM gateway. --replace drops stale onboard entries."
            ),
        }
    )
    steps.append(
        {
            "id": "set_model_allowlist",
            "argv": [
                "openclaw",
                "config",
                "set",
                "agents.defaults.models",
                json.dumps(allowlist),
                "--replace",
            ],
            "notes": (
                "Allowlist all catalogued models; primary remains agents.defaults.model.primary. "
                "--replace drops stale onboard entries."
            ),
        }
    )
    steps.append(
        {
            "id": "sync_session_models",
            "action": "sync_session_models",
            "notes": (
                "Control UI pins model per session in sessions.json and new dashboard "
                "sessions inherit the old pin; re-pin sticky webchat/dashboard sessions "
                "to bindings modelId after catalog/primary updates."
            ),
        }
    )
    steps.append(
        {
            "id": "heartbeat_off",
            "argv": [
                "openclaw",
                "config",
                "set",
                "agents.defaults.heartbeat.every",
                oc["heartbeatEvery"],
            ],
            "notes": "Critical for small local models (MVP2 lesson).",
        }
    )
    steps.append(
        {
            "id": "tools_profile",
            "argv": ["openclaw", "config", "set", "tools.profile", oc["toolsProfile"]],
        }
    )
    deny = oc.get("toolsDeny") or []
    steps.append(
        {
            "id": "tools_deny",
            "argv": [
                "openclaw",
                "config",
                "set",
                "tools.deny",
                json.dumps(deny),
            ],
        }
    )
    # MVP2: empty skills list — default skill flood confuses small local models.
    skills = oc.get("skills")
    if skills is not None:
        steps.append(
            {
                "id": "skills_empty",
                "argv": [
                    "openclaw",
                    "config",
                    "set",
                    "agents.defaults.skills",
                    json.dumps(skills),
                ],
                "notes": "Prefer [] for conversational_smoke_local models.",
            }
        )
    steps.append(
        {
            "id": "gateway_bind",
            "argv": ["openclaw", "config", "set", "gateway.bind", oc["gatewayBind"]],
        }
    )
    origins = oc.get("controlUiAllowedOrigins") or []
    steps.append(
        {
            "id": "control_ui_origins",
            "argv": [
                "openclaw",
                "config",
                "set",
                "gateway.controlUi.allowedOrigins",
                json.dumps(origins),
            ],
        }
    )
    steps.append(
        {
            "id": "config_validate",
            "argv": ["openclaw", "config", "validate"],
        }
    )
    steps.append(
        {
            "id": "gateway_restart",
            "argv": ["openclaw", "gateway", "restart"],
            "notes": "Reload after config changes.",
        }
    )
    return steps


def build_onboard_argv(bindings: dict[str, Any]) -> list[str]:
    """Non-interactive onboard for greenfield hosts (MVP2 Appendix E shape)."""
    oc = bindings["openclaw"]
    inf = bindings["inference"]
    argv = [
        "openclaw",
        "onboard",
        "--non-interactive",
        "--accept-risk",
        "--mode",
        "local",
        "--auth-choice",
        "custom-api-key",
        "--custom-base-url",
        inf["baseUrl"],
        "--custom-model-id",
        inf["modelId"],
        "--custom-compatibility",
        inf.get("compatibility", "openai"),
        "--gateway-bind",
        oc.get("gatewayBind", "loopback"),
        "--install-daemon",
        "--daemon-runtime",
        "node",
    ]
    if oc.get("skipBootstrap", True):
        argv.append("--skip-bootstrap")
    if oc.get("skipSkillsOnOnboard", True):
        argv.append("--skip-skills")
    argv.append("--json")
    return argv


def render(
    forged: dict[str, Any],
    bindings: dict[str, Any],
    staging_dir: Path,
    suite: dict[str, Any] | None = None,
    *,
    stamp: str | None = None,
) -> dict[str, Any]:
    workspace = staging_dir / "workspace"
    stamp = stamp or _stamps.stamp_from_staging(staging_dir) or _stamps.utc_stamp()
    write_text(workspace / "IDENTITY.md", _identity_md(forged))
    write_text(workspace / "SOUL.md", _soul_md(forged))
    write_text(workspace / "AGENTS.md", _agents_md(forged, suite=suite))

    forged_name = _stamps.stamped_filename("forged-agent", stamp)
    write_json(staging_dir / forged_name, forged)
    suite_name = None
    if suite is not None:
        suite_name = _stamps.stamped_filename("commission-suite", stamp)
        write_json(staging_dir / suite_name, suite)

    cli_plan = {
        "schemaVersion": "0.1.0",
        "runtime": "openclaw",
        "configEnactment": "openclaw_cli",
        "configPatchInventory": "forbidden",
        "artifactStamp": stamp,
        "onboard": {
            "when": "greenfield_or_missing_runtime",
            "argv": build_onboard_argv(bindings),
            "envPassthrough": [
                {
                    "name": bindings["inference"].get("apiKeyEnv", "INFERENCE_API_KEY"),
                    "optional": bindings["inference"].get("apiKeyOptional", True),
                    "notes": "OpenClaw custom-api-key onboard may read key from env/prompt; do not bake into forge or staging.",
                }
            ],
        },
        "steps": build_cli_plan(bindings),
    }
    write_json(staging_dir / "cli-plan.json", cli_plan)

    files = [
        "workspace/IDENTITY.md",
        "workspace/SOUL.md",
        "workspace/AGENTS.md",
        "cli-plan.json",
        forged_name,
    ]
    if suite_name:
        files.append(suite_name)

    meta = {
        "archetypeId": forged.get("archetypeId"),
        "forgedVersion": forged.get("version"),
        "instanceId": bindings.get("instanceId"),
        "targetHost": bindings.get("target", {}).get("host"),
        "commissionSuiteId": (suite or {}).get("suiteId"),
        "artifactStamp": stamp,
        "files": files,
    }
    write_json(staging_dir / "render-meta.json", meta)
    return meta
