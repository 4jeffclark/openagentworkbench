"""Render forged agent + bindings into Hermes SOUL/AGENTS + CLI plan (no SSH).

MVP4.2 semantic map:
- identity + context (style, principles, smokeMarker) -> SOUL.md (single primary persona file)
- session/ops instructions -> AGENTS.md
- No separate IDENTITY.md (Hermes has no IDENTITY slot; compose into SOUL)
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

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


# Toolsets disabled for governed thin conversational smoke (OpenClaw toolsDeny=* analogue).
# Leave nothing tool-callable: small models (e.g. qwen2.5:7b) otherwise emit tool JSON as chat
# and contaminate sessions. L4 file probe becomes soft-skip when file tools are off.
DEFAULT_DISABLE_TOOLSETS: list[str] = [
    "web",
    "browser",
    "code_execution",
    "vision",
    "image_gen",
    "tts",
    "skills",
    "todo",
    "memory",
    "session_search",
    "clarify",
    "delegation",
    "cronjob",
    "computer_use",
    "file",
    "terminal",
]


def hermes_home_hint(bindings: dict[str, Any]) -> str:
    """Documented HERMES_HOME path for profile (default Hermes layout)."""
    profile = (bindings.get("hermes") or {}).get("profileName", "baseline")
    remote_home = (bindings.get("target") or {}).get("remoteHome", "/home/agent")
    return f"{remote_home}/.hermes/profiles/{profile}"


def _soul_md(forged: dict[str, Any]) -> str:
    """Compose forged identity + context into Hermes SOUL.md (system-prompt slot #1)."""
    ident = forged["identity"]
    ctx = forged.get("context") or {}
    marker = ctx.get("smokeMarker", "")
    lines = [
        f"# {ident['displayName']}",
        "",
        f"**Role:** {ident['role']}",
        "",
    ]
    if ident.get("summary"):
        lines.extend([ident["summary"], ""])
    if ctx.get("style"):
        lines.extend(["## Interaction style", "", ctx["style"], ""])
    lines.append("## Principles")
    lines.append("")
    for p in ctx.get("principles", []):
        lines.append(f"- {p}")
    lines.append("")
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
    lines.extend(
        [
            f"This identity comes from {instance_brand_phrase()} forged archetype. "
            "Do not invent a different employee persona.",
            "",
        ]
    )
    lines.append(_cs.soul_suite_hints(forged))
    return "\n".join(lines)


def _agents_md(forged: dict[str, Any], suite: dict[str, Any] | None = None) -> str:
    """Ops / session operating instructions (Hermes AGENTS.md)."""
    ctx = forged.get("context") or {}
    marker = ctx.get("smokeMarker", "")
    lines = [
        "# Agent operating notes",
        "",
        "- Always answer user messages with normal human-visible text.",
        "- Prefer short factual replies for smoke checks.",
        "- Stay within commissioned authority; say when something is out of scope.",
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
    """Ordered Hermes CLI enactments from MVP4.0 spike (no claw migrate)."""
    hermes = bindings.get("hermes") or {}
    inf = bindings["inference"]
    profile = hermes.get("profileName", "baseline")
    disable = hermes.get("disableToolsets") or list(DEFAULT_DISABLE_TOOLSETS)
    api_key_env = inf.get("apiKeyEnv", "OPENAI_API_KEY")
    steps: list[dict[str, Any]] = []

    steps.append(
        {
            "id": "profile_create",
            "argv": ["hermes", "profile", "create", profile],
            "notes": "Creates HERMES_HOME and seeds a default SOUL.md — adapter must overwrite SOUL before chat.",
            "when": "missing_profile",
        }
    )
    if hermes.get("setAsDefaultProfile", True) is not False:
        steps.append(
            {
                "id": "profile_use_default",
                "argv": ["hermes", "profile", "use", profile],
                "notes": (
                    "Sticky default so bare `hermes chat` targets this profile "
                    "(same as hermes profile use). Automation still passes -p for explicitness."
                ),
            }
        )
    steps.append(
        {
            "id": "setup_noninteractive_guidance",
            "argv": ["hermes", "-p", profile, "setup", "--non-interactive"],
            "notes": "Non-TTY prints config-set guidance only; not Blank Slate.",
            "optional": True,
        }
    )
    steps.append(
        {
            "id": "set_model_provider",
            "argv": ["hermes", "-p", profile, "config", "set", "model.provider", "custom"],
        }
    )
    steps.append(
        {
            "id": "set_model_base_url",
            "argv": [
                "hermes",
                "-p",
                profile,
                "config",
                "set",
                "model.base_url",
                inf["baseUrl"],
            ],
        }
    )
    steps.append(
        {
            "id": "set_model_default",
            "argv": [
                "hermes",
                "-p",
                profile,
                "config",
                "set",
                "model.default",
                inf["modelId"],
            ],
            "notes": "Prefer OAW gateway virtual oaw/commission (≥64K backends; MVP5.16 HA).",
        }
    )
    steps.append(
        {
            "id": "set_api_key_env",
            "argv": [
                "hermes",
                "-p",
                profile,
                "config",
                "set",
                api_key_env,
                "__INJECT_AT_APPLY__",
            ],
            "notes": (
                "Value never written to staging. Apply injects from operator env / OpenBao "
                f"into profile .env via hermes config set {api_key_env}."
            ),
            "secretRef": api_key_env,
            "optional": inf.get("apiKeyOptional", True),
        }
    )
    steps.append(
        {
            "id": "tools_disable_minimal",
            "argv": ["hermes", "-p", profile, "tools", "disable", "--platform", "cli", *disable],
            "notes": "Thin smoke: disable listed toolsets (default includes file+terminal).",
        }
    )
    steps.append(
        {
            "id": "materialize_soul",
            "action": "scp_workspace_file",
            "localRel": "workspace/SOUL.md",
            "remoteRel": "SOUL.md",
            "notes": "Overwrite profile-seeded SOUL before first chat.",
        }
    )
    steps.append(
        {
            "id": "materialize_agents",
            "action": "scp_workspace_file",
            "localRel": "workspace/AGENTS.md",
            "remoteRel": "AGENTS.md",
        }
    )
    steps.append(
        {
            "id": "doctor",
            "argv": ["hermes", "-p", profile, "doctor"],
            "notes": "validate primitive",
        }
    )
    return steps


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
    write_text(workspace / "SOUL.md", _soul_md(forged))
    write_text(workspace / "AGENTS.md", _agents_md(forged, suite=suite))

    forged_name = _stamps.stamped_filename("forged-agent", stamp)
    write_json(staging_dir / forged_name, forged)
    suite_name = None
    if suite is not None:
        suite_name = _stamps.stamped_filename("commission-suite", stamp)
        write_json(staging_dir / suite_name, suite)

    hermes = bindings.get("hermes") or {}
    profile = hermes.get("profileName", "baseline")
    cli_plan = {
        "schemaVersion": "0.1.0",
        "runtime": "hermes",
        "configEnactment": "hermes_cli",
        "clawMigrate": "forbidden",
        "artifactStamp": stamp,
        "profileName": profile,
        "hermesHomeHint": hermes_home_hint(bindings),
        "semanticMap": {
            "identityAndContext": "workspace/SOUL.md",
            "operatingInstructions": "workspace/AGENTS.md",
            "identityMd": "not_used_on_hermes",
        },
        "steps": build_cli_plan(bindings),
        "envPassthrough": [
            {
                "name": bindings["inference"].get("apiKeyEnv", "OPENAI_API_KEY"),
                "optional": bindings["inference"].get("apiKeyOptional", True),
                "notes": "Injected into profile .env at apply; never bake into forge or staging.",
            }
        ],
    }
    write_json(staging_dir / "cli-plan.json", cli_plan)

    files = [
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
        "runtime": "hermes",
        "profileName": profile,
        "hermesHomeHint": hermes_home_hint(bindings),
        "commissionSuiteId": (suite or {}).get("suiteId"),
        "artifactStamp": stamp,
        "files": files,
        "capabilityNotes": {
            "operator_cli": "provided",
            "operator_web_ui": "not_provided",
            "claw_migrate": "forbidden",
        },
    }
    write_json(staging_dir / "render-meta.json", meta)
    return meta
