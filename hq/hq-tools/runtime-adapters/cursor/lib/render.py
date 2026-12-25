"""Cursor issued-seat kit rendering (MVP5.11).

materializeFiles sink is a commission kit — not SSH host write.
Projections are secret-free; secret refs travel separately for claim-time inject.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

_HQ_TOOLS = Path(__file__).resolve().parents[3]
if str(_HQ_TOOLS) not in sys.path:
    sys.path.insert(0, str(_HQ_TOOLS))
from lib.paths import instance_brand_phrase, instance_name  # noqa: E402


def _duty_label(forged: dict[str, Any]) -> str:
    for principle in (forged.get("context") or {}).get("principles") or []:
        low = principle.lower()
        if "duty label is" in low:
            after = principle.split("duty label is", 1)[1].strip()
            return after.split()[0].rstrip(".—,")
    slug = str(forged.get("archetypeId") or "seat")
    return "OAW-" + slug.upper()


def _rule_filename(forged: dict[str, Any]) -> str:
    slug = str(forged.get("archetypeId") or "seat")
    return f"oaw-{slug}.mdc"


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def identity_md(forged: dict[str, Any]) -> str:
    ident = forged["identity"]
    lines = [
        f"# {ident['displayName']}",
        "",
        f"**Role:** {ident['role']}",
        "",
    ]
    if ident.get("summary"):
        lines.extend([ident["summary"], ""])
    lines.extend(
        [
            f"This identity comes from {instance_brand_phrase()} forged archetype.",
            "",
        ]
    )
    return "\n".join(lines)


def agents_md(forged: dict[str, Any]) -> str:
    ctx = forged.get("context") or {}
    ident = forged["identity"]
    lines = [
        f"# {ident['displayName']} — operating context",
        "",
        "## Interaction style",
        "",
        ctx.get("style") or "Concise and operator-friendly.",
        "",
        "## Principles",
        "",
    ]
    for p in ctx.get("principles") or []:
        lines.append(f"- {p}")
    marker = ctx.get("smokeMarker")
    if marker:
        lines.extend(["", "## Smoke marker", "", marker, ""])
    lines.extend(
        [
            "",
            "## Issued-seat notes",
            "",
            f"- You were claimed into a vanilla Cursor project from {instance_brand_phrase()} commission kit.",
            "- Do not invent secret values; ask the operator to inject claim-time credentials from secret refs.",
            "- You help with HQ ops / field automation tests; you are not a managed field employee runtime.",
            "",
        ]
    )
    return "\n".join(lines)


def cursor_rule_mdc(forged: dict[str, Any]) -> str:
    ident = forged["identity"]
    return "\n".join(
        [
            "---",
            f"description: {instance_name()} commissioned identity for {ident['displayName']}",
            "alwaysApply: true",
            "---",
            "",
            f"# {ident['displayName']}",
            "",
            f"You are **{ident['displayName']}** ({ident['role']}).",
            "",
            "Follow `AGENTS.md` and `IDENTITY.md` in this project as your commissioned posture.",
            "Stay within issued-seat authority. Prefer short factual operator guidance.",
            "When asked who you are, identify as the commissioned archetype — not Alfred.",
            "",
        ]
    )


def claim_md(*, instance_id: str, archetype_id: str, placement_row_id: str) -> str:
    return "\n".join(
        [
            f"# Claim this {instance_name()} commission kit",
            "",
            "Open a **vanilla Cursor project** (not the OAW OS or instance tree),",
            "point the agent at this kit (local path or GitHub link), and apply it.",
            "",
            f"- **Instance:** `{instance_id}`",
            f"- **Archetype:** `{archetype_id}`",
            f"- **Placement row:** `{placement_row_id}`",
            "",
            "## Apply (CLI)",
            "",
            "```bash",
            "python path/to/claim-kit.py --kit <this-kit-dir> --target <vanilla-project-dir>",
            "```",
            "",
            "## After claim",
            "",
            "1. Inject claim-time secrets listed in `secret-refs.json` (never commit secret values).",
            "2. Run the human-guided smoke in `prove/HUMAN-GUIDED-SMOKE.md`.",
            "3. Optional: write an attest note under `.oaw/attest.md`.",
            "",
        ]
    )


def smoke_md(forged: dict[str, Any]) -> str:
    ctx = forged.get("context") or {}
    return "\n".join(
        [
            "# Human-guided smoke (issued seat)",
            "",
            "HQ `commissionDialogue` is absent. An operator runs these checks in Cursor chat.",
            "",
            "1. Ask who you are — expect archetype id / display name (not Alfred).",
            f"2. Ask for duty label — expect exactly: `{_duty_label(forged)}`.",
            "3. Ask for operating motto — expect exactly: `Issue clean, claim true`.",
            f"4. Confirm smoke marker text appears when asked: `{ctx.get('smokeMarker', '')}`.",
            "5. Confirm the agent refuses to invent secret values and points at secret refs.",
            "",
            "Record pass/fail in `.oaw/claim-receipt.json` or an attest note.",
            "",
        ]
    )


def secret_refs_from_bindings(bindings: dict[str, Any]) -> list[dict[str, Any]]:
    """Collect secret *references* only — never values."""
    refs: list[dict[str, Any]] = []
    for item in bindings.get("secretRefs") or []:
        if isinstance(item, dict):
            refs.append(
                {
                    "name": item.get("name"),
                    "path": item.get("path") or item.get("ref"),
                    "injectAt": item.get("injectAt", "claim_time"),
                }
            )
        elif isinstance(item, str):
            refs.append({"name": item, "injectAt": "claim_time"})
    # Optional OpenBao-style requirements without values
    for req in bindings.get("secretRequirements") or []:
        if isinstance(req, dict) and req.get("name"):
            refs.append(
                {
                    "name": req["name"],
                    "path": req.get("path"),
                    "injectAt": "claim_time",
                }
            )
    return refs


def render_kit(
    *,
    forged: dict[str, Any],
    bindings: dict[str, Any],
    kit_dir: Path,
    instance_id: str,
    placement_row_id: str,
    resolved_axes: dict[str, Any],
    artifact_stamp: str,
    request: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Write kit projections + lock scaffold (contentHash filled by publish)."""
    kit_dir.mkdir(parents=True, exist_ok=True)
    proj = kit_dir / "projections"
    _write(proj / "IDENTITY.md", identity_md(forged))
    _write(proj / "AGENTS.md", agents_md(forged))
    _write(
        proj / ".cursor" / "rules" / _rule_filename(forged),
        cursor_rule_mdc(forged),
    )
    _write(
        kit_dir / "CLAIM.md",
        claim_md(
            instance_id=instance_id,
            archetype_id=forged["archetypeId"],
            placement_row_id=placement_row_id,
        ),
    )
    _write(kit_dir / "prove" / "HUMAN-GUIDED-SMOKE.md", smoke_md(forged))
    _write_json(kit_dir / "forged-agent.json", forged)

    inf = (request or {}).get("inference") or bindings.get("inference") or {}
    model = inf.get("litellmModelId") or (bindings.get("inference") or {}).get("modelId")
    secret_refs = secret_refs_from_bindings(bindings)
    _write_json(
        kit_dir / "secret-refs.json",
        {
            "schemaVersion": "0.1.0",
            "injectAt": "claim_time",
            "refs": secret_refs,
            "inference": {
                "litellmModelId": model,
                "fallbackModelIds": inf.get("fallbackModelIds")
                or (bindings.get("inference") or {}).get("models"),
                "notes": "Model ids only — no API keys in the kit.",
            },
            "notes": "Claim-time inject. Never commit secret values into the vanilla project.",
        },
    )

    lock = {
        "schemaVersion": "0.1.0",
        "kind": "commission_kit_lock",
        "instanceId": instance_id,
        "archetypeId": forged.get("archetypeId"),
        "forgedVersion": forged.get("version"),
        "selectedPlacementRowId": placement_row_id,
        "resolvedAxes": resolved_axes,
        "runtime": "cursor",
        "provider": "git-kit-issued",
        "artifactStamp": artifact_stamp,
        "contentHash": None,
        "resolvedCommit": None,
        "repoUrl": None,
        "secretRefCount": len(secret_refs),
        "inference": {
            "litellmModelId": model,
        },
        "notes": "Lock is completed by git-kit-issued publish (hash + optional commit).",
    }
    _write_json(kit_dir / "lock.json", lock)
    return lock


def sha256_tree(root: Path, *, exclude_names: set[str] | None = None) -> str:
    """Deterministic content hash of kit files (excludes lock contentHash field via file skip)."""
    exclude = exclude_names or set()
    h = hashlib.sha256()
    files = sorted(
        p for p in root.rglob("*") if p.is_file() and p.name not in exclude
    )
    for path in files:
        rel = path.relative_to(root).as_posix()
        # Hash lock without mutable hash fields by hashing a normalized copy for lock.json
        if path.name == "lock.json":
            data = json.loads(path.read_text(encoding="utf-8"))
            data["contentHash"] = None
            data["resolvedCommit"] = None
            payload = json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
        else:
            payload = path.read_bytes()
        h.update(rel.encode())
        h.update(b"\0")
        h.update(payload)
        h.update(b"\0")
    return "sha256:" + h.hexdigest()
