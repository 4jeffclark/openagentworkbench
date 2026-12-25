#!/usr/bin/env python3
"""HQ issued-seat orchestration: mediate → issue kit → publish lock → lineage (MVP5.12).

Does not push to GitHub (operator-owned). Does not claim into a project.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_HQ_TOOLS = Path(__file__).resolve().parents[3]
if str(_HQ_TOOLS) not in sys.path:
    sys.path.insert(0, str(_HQ_TOOLS))
from lib.paths import hq_tools_root, lineage_root, runtime_ops_root  # noqa: E402

_TOOLS = hq_tools_root()
_PLACEMENT = _TOOLS / "control-plane" / "placement"
_CURSOR_LIB = _TOOLS / "runtime-adapters" / "cursor" / "lib"
_GITKIT_LIB = _TOOLS / "deployment-providers" / "git-kit-issued" / "lib"
_SHARED = _TOOLS / "runtime-adapters" / "shared"
for p in (_PLACEMENT, _CURSOR_LIB, _GITKIT_LIB, _SHARED):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import artifact_stamp as stamps  # noqa: E402
import mediate as mediation  # noqa: E402
import publish as pub  # noqa: E402
import render as kit_render  # noqa: E402


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _load_yaml(path: Path) -> dict:
    try:
        import yaml  # type: ignore
    except ImportError as exc:
        raise SystemExit("PyYAML required to load adapter.yaml") from exc
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def resolved_axes_from_row(row: dict[str, Any]) -> dict[str, Any]:
    axes: dict[str, Any] = {
        "infrastructureTenancy": row.get("infrastructureTenancy"),
        "hqOperability": row.get("hqOperability"),
        "capabilityFidelity": row.get("capabilityFidelity"),
    }
    if row.get("uxPresence") is not None:
        axes["uxPresence"] = row["uxPresence"]
    if row.get("licensedDegradations"):
        axes["licensedDegradations"] = list(row["licensedDegradations"])
    return axes


def merge_inference(bindings: dict[str, Any], request: dict[str, Any]) -> dict[str, Any]:
    out = json.loads(json.dumps(bindings))
    inf = request.get("inference") or {}
    model = inf.get("litellmModelId")
    if not model:
        return out
    slot = out.setdefault("inference", {})
    slot["modelId"] = model
    if inf.get("fallbackModelIds"):
        slot["models"] = list(inf["fallbackModelIds"])
    slot["selectedBy"] = "deployment_request"
    return out


def build_lineage(
    *,
    request: dict[str, Any],
    forged: dict[str, Any],
    placement_row: dict[str, Any],
    mediation_result: dict[str, Any],
    lock: dict[str, Any],
    kit_dir: Path,
    bindings_path: str,
    stamp: str,
    dry_run: bool,
) -> dict[str, Any]:
    return {
        "schemaVersion": "0.1.0",
        "spiral": "MVP5.12",
        "kind": "issued_seat_kit_lineage",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "artifactStamp": stamp,
        "dryRun": dry_run,
        "requestId": request.get("requestId"),
        "outcomeNeed": request.get("outcomeNeed"),
        "archetypeId": forged.get("archetypeId"),
        "forgedVersion": forged.get("version"),
        "instanceId": lock.get("instanceId"),
        "selectedPlacementRowId": request.get("selectedPlacementRowId"),
        "resolvedAxes": resolved_axes_from_row(placement_row),
        "runtime": "cursor",
        "provider": "git-kit-issued",
        "inference": {
            "litellmModelId": (request.get("inference") or {}).get("litellmModelId"),
        },
        "mediation": {
            "outcome": mediation_result.get("outcome"),
            "placementRowId": mediation_result.get("placementRowId"),
            "reasons": mediation_result.get("reasons"),
        },
        "kit": {
            "kitDir": str(kit_dir),
            "contentHash": lock.get("contentHash"),
            "resolvedCommit": lock.get("resolvedCommit"),
            "repoUrl": lock.get("repoUrl"),
            "githubPublish": lock.get("githubPublish"),
        },
        "bindingsPath": bindings_path,
        "approvalBoundary": "artifact_driven",
        "notes": (
            "Issued-seat lineage: instance + placement + kit hash/commit. "
            "Secret values never appear. Claim is a separate operator step."
        ),
    }


def issue(args: argparse.Namespace) -> int:
    request = _load(Path(args.request))
    forged_path = Path(args.forged or request.get("forgedRef") or "")
    if not forged_path.is_file():
        raise SystemExit(f"forged not found: {forged_path}")
    forged = _load(forged_path)

    if request.get("provider") != "git-kit-issued":
        raise SystemExit("Track C issue requires provider=git-kit-issued")
    if request.get("runtime") != "cursor":
        raise SystemExit("Track C issue requires runtime=cursor")

    row_id = request["selectedPlacementRowId"]
    row, forbidden = mediation.placement_by_id(forged, row_id)
    if forbidden:
        raise SystemExit(f"refusing forbidden placement: {row_id}")

    adapter = _load_yaml(_TOOLS / "runtime-adapters" / "cursor" / "adapter.yaml")
    provider = _load(_TOOLS / "deployment-providers" / "git-kit-issued" / "provider.json")
    compat = forged.get("compatibility") or {}
    mediation_result = mediation.mediate(
        placement_row=row,
        adapter=adapter,
        provider=provider,
        required_features=list(compat.get("minRuntimeFeatures") or []),
        feature_requirements=list(compat.get("featureRequirements") or []),
        archetype_id=forged.get("archetypeId"),
        runtime="cursor",
    )
    if mediation_result["outcome"] == mediation.OUTCOME_INCOMPATIBLE:
        print(json.dumps(mediation_result, indent=2))
        raise SystemExit("mediation incompatible; abort issue")

    bindings_src = Path(args.bindings)
    bindings = merge_inference(_load(bindings_src), request)
    stamp = args.artifact_stamp or stamps.utc_stamp()
    instance_id = args.instance_id or f"{forged['archetypeId']}-{stamp.lower()}"
    kit_dir = Path(
        args.kit_out
        or str(
            runtime_ops_root("cursor")
            / "kits"
            / f"{forged['archetypeId']}-{stamp}"
        )
    )
    axes = resolved_axes_from_row(row)

    if args.dry_run:
        lock = {
            "instanceId": instance_id,
            "contentHash": None,
            "resolvedCommit": None,
            "repoUrl": args.repo_url,
        }
        lineage = build_lineage(
            request=request,
            forged=forged,
            placement_row=row,
            mediation_result=mediation_result,
            lock=lock,
            kit_dir=kit_dir,
            bindings_path=str(bindings_src),
            stamp=stamp,
            dry_run=True,
        )
        dest = lineage_root()
        dest.mkdir(parents=True, exist_ok=True)
        out = dest / f"issued-lineage-{stamp}.json"
        out.write_text(json.dumps(lineage, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(lineage, indent=2))
        print(f"Lineage (dry-run) -> {out}", file=sys.stderr)
        return 0

    lock = kit_render.render_kit(
        forged=forged,
        bindings=bindings,
        kit_dir=kit_dir,
        instance_id=instance_id,
        placement_row_id=row_id,
        resolved_axes=axes,
        artifact_stamp=stamp,
        request=request,
    )
    content_hash = kit_render.sha256_tree(kit_dir)
    lock = pub.publish_kit(
        kit_dir=kit_dir,
        content_hash=content_hash,
        repo_url=args.repo_url,
        local_git_commit=args.local_git_commit or args.publish_github,
        publish_github=args.publish_github,
        execute_github=args.execute_github,
        github_branch=args.github_branch,
    )
    lineage = build_lineage(
        request=request,
        forged=forged,
        placement_row=row,
        mediation_result=mediation_result,
        lock=lock,
        kit_dir=kit_dir,
        bindings_path=str(bindings_src),
        stamp=stamp,
        dry_run=False,
    )
    lineage_root().mkdir(parents=True, exist_ok=True)
    out = lineage_root() / f"issued-lineage-{stamp}.json"
    out.write_text(json.dumps(lineage, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(lineage, indent=2))
    print(f"Kit -> {kit_dir}", file=sys.stderr)
    print(f"Lineage -> {out}", file=sys.stderr)
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="MVP5 Track C issue Cursor seat kit")
    p.add_argument("--request", required=True)
    p.add_argument("--forged")
    p.add_argument("--bindings", required=True)
    p.add_argument("--kit-out")
    p.add_argument("--instance-id")
    p.add_argument("--repo-url")
    p.add_argument(
        "--local-git-commit",
        action="store_true",
        help="Commit kit locally for resolvedCommit SHA",
    )
    p.add_argument(
        "--publish-github",
        action="store_true",
        help="Plan/execute GitHub publish (token from OAW_GITHUB_TOKEN, OAW_GITHUB_TOKEN, or GITHUB_TOKEN)",
    )
    p.add_argument(
        "--execute-github",
        action="store_true",
        help="With --publish-github: actually create/push (default dry-run plan)",
    )
    p.add_argument("--github-branch", default="main")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--artifact-stamp")
    args = p.parse_args(argv)
    if args.publish_github and not args.repo_url and not args.dry_run:
        raise SystemExit("--publish-github requires --repo-url")
    try:
        return issue(args)
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
