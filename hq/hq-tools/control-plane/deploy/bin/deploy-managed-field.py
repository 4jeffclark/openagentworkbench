#!/usr/bin/env python3
"""HQ managed-field deploy orchestration (MVP5.7–5.10).

Mediate placement → assume preprovisioned host from inventory → materialize-all → lineage.
Does not create, destroy, or retire LXC containers (humans add/retire inventory rows).
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_HQ_TOOLS = Path(__file__).resolve().parents[3]
if str(_HQ_TOOLS) not in sys.path:
    sys.path.insert(0, str(_HQ_TOOLS))
from lib.paths import (  # noqa: E402
    compute_inventory_path,
    hq_tools_root,
    instance_root,
    lineage_root,
    runtime_ops_root,
)

_TOOLS = hq_tools_root()
_PLACEMENT = _TOOLS / "control-plane" / "placement"
_INFRA_LIB = _TOOLS / "deployment-providers" / "managed-infra" / "lib"
for p in (_PLACEMENT, _INFRA_LIB):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import inventory as inv  # noqa: E402
import mediate as mediation  # noqa: E402

_SHARED = _TOOLS / "runtime-adapters" / "shared"
if str(_SHARED) not in sys.path:
    sys.path.insert(0, str(_SHARED))
import artifact_stamp as stamps  # noqa: E402


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _load_yaml(path: Path) -> dict:
    try:
        import yaml  # type: ignore
    except ImportError as exc:
        raise SystemExit("PyYAML required to load adapter.yaml") from exc
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def merge_inference_into_bindings(
    bindings: dict[str, Any], request: dict[str, Any]
) -> dict[str, Any]:
    """MVP5.8/5.9 — apply per-agent LiteLLM selection from deployment request.

    Never writes secret values; only model ids / optional notes.
    """
    out = json.loads(json.dumps(bindings))  # deep copy via JSON
    inf = request.get("inference") or {}
    model = inf.get("litellmModelId")
    if not model:
        return out
    slot = out.setdefault("inference", {})
    slot["modelId"] = model
    fallbacks = inf.get("fallbackModelIds")
    if fallbacks:
        slot["models"] = list(fallbacks)
    if inf.get("notes"):
        slot["deployRequestNotes"] = inf["notes"]
    slot["selectedBy"] = "deployment_request"
    return out


def resolved_axes_from_row(row: dict[str, Any]) -> dict[str, Any]:
    """Audit snapshot of placement axes from the selected allowed row.

    Request still carries axes only via selectedPlacementRowId; lineage
    denormalizes for audit without reopening the forge.
    """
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


def build_lineage(
    *,
    request: dict[str, Any],
    forged: dict[str, Any],
    placement_row: dict[str, Any],
    mediation_result: dict[str, Any],
    host: dict[str, Any],
    bindings_path: str,
    adapter_receipt: str | None,
    stamp: str,
    dry_run: bool,
) -> dict[str, Any]:
    return {
        "schemaVersion": "0.1.0",
        "spiral": "MVP5.10",
        "kind": "managed_field_deploy_lineage",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "artifactStamp": stamp,
        "dryRun": dry_run,
        "requestId": request.get("requestId"),
        "outcomeNeed": request.get("outcomeNeed"),
        "archetypeId": forged.get("archetypeId"),
        "forgedVersion": forged.get("version"),
        "selectedPlacementRowId": request.get("selectedPlacementRowId"),
        "resolvedAxes": resolved_axes_from_row(placement_row),
        "runtime": request.get("runtime"),
        "provider": request.get("provider"),
        "inference": {
            "litellmModelId": (request.get("inference") or {}).get("litellmModelId"),
            "fallbackModelIds": (request.get("inference") or {}).get("fallbackModelIds"),
        },
        "mediation": {
            "outcome": mediation_result.get("outcome"),
            "placementRowId": mediation_result.get("placementRowId"),
            "reasons": mediation_result.get("reasons"),
        },
        "host": host,
        "bindingsPath": bindings_path,
        "adapterReceiptPath": adapter_receipt,
        "approvalBoundary": "artifact_driven",
        "notes": (
            "Lineage records placement row id + resolved axes + mediation + host + model. "
            "Secret values never appear here. Hosts are assumed preprovisioned."
        ),
    }


def run_materialize_all(
    *,
    runtime: str,
    forged: Path,
    bindings: Path,
    staging: Path,
    stamp: str,
) -> tuple[int, Path | None]:
    if runtime == "openclaw":
        script = _TOOLS / "runtime-adapters" / "openclaw" / "bin" / "materialize.py"
    elif runtime == "hermes":
        script = _TOOLS / "runtime-adapters" / "hermes" / "bin" / "materialize.py"
    else:
        raise ValueError(f"managed-field deploy does not support runtime={runtime!r}")

    cmd = [
        sys.executable,
        str(script),
        "materialize-all",
        "--forged",
        str(forged),
        "--bindings",
        str(bindings),
        "--staging",
        str(staging),
        "--artifact-stamp",
        stamp,
    ]
    proc = subprocess.run(cmd, cwd=str(instance_root()))
    receipts = runtime_ops_root(runtime) / "receipts"
    latest = None
    if receipts.is_dir():
        files = sorted(receipts.glob("receipt-*.json"))
        if files:
            latest = files[-1]
    return proc.returncode, latest


def deploy(args: argparse.Namespace) -> int:
    request = _load(Path(args.request))
    forged_path = Path(args.forged or request.get("forgedRef") or "")
    if not forged_path.is_file():
        raise SystemExit(f"forged not found: {forged_path}")
    forged = _load(forged_path)

    if request.get("provider") != "managed-infra":
        raise SystemExit("Track B deploy requires provider=managed-infra")
    if request.get("runtime") not in {"openclaw", "hermes"}:
        raise SystemExit("Track B deploy requires runtime openclaw|hermes")

    row_id = request["selectedPlacementRowId"]
    row, forbidden = mediation.placement_by_id(forged, row_id)
    if forbidden:
        raise SystemExit(f"refusing forbidden placement: {row_id}")

    adapter_path = (
        _TOOLS / "runtime-adapters" / request["runtime"] / "adapter.yaml"
    )
    provider_path = (
        _TOOLS / "deployment-providers" / "managed-infra" / "provider.json"
    )
    adapter = _load_yaml(adapter_path)
    provider = _load(provider_path)
    compat = forged.get("compatibility") or {}
    mediation_result = mediation.mediate(
        placement_row=row,
        adapter=adapter,
        provider=provider,
        required_features=list(compat.get("minRuntimeFeatures") or []),
        feature_requirements=list(compat.get("featureRequirements") or []),
        archetype_id=forged.get("archetypeId"),
        runtime=request.get("runtime"),
    )
    if mediation_result["outcome"] == mediation.OUTCOME_INCOMPATIBLE:
        print(json.dumps(mediation_result, indent=2))
        raise SystemExit("mediation incompatible; abort deploy")

    bindings_src = Path(args.bindings)
    bindings = _load(bindings_src)
    bindings = merge_inference_into_bindings(bindings, request)

    stamp = args.artifact_stamp or stamps.utc_stamp()

    if args.hostname or args.ip:
        host_rec = inv.assume_from_inventory(
            inventory_path=Path(args.inventory),
            hostname=args.hostname,
            ip_address=args.ip,
        )
        bindings.setdefault("target", {})["host"] = host_rec.ip_address
    else:
        host_rec = inv.assume_from_bindings(bindings)

    host_dict = host_rec.to_dict()

    if args.dry_run:
        lineage = build_lineage(
            request=request,
            forged=forged,
            placement_row=row,
            mediation_result=mediation_result,
            host=host_dict,
            bindings_path=str(bindings_src),
            adapter_receipt=None,
            stamp=stamp,
            dry_run=True,
        )
        dest = lineage_root()
        dest.mkdir(parents=True, exist_ok=True)
        out = dest / f"lineage-{stamp}.json"
        out.write_text(json.dumps(lineage, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(lineage, indent=2))
        print(f"Lineage (dry-run) -> {out}", file=sys.stderr)
        return 0

    if args.update_inventory_status:
        inv.set_host_status(
            inventory_path=Path(args.inventory),
            hostname=host_rec.hostname if host_rec.source != "bindings" else None,
            ip_address=host_rec.ip_address,
            status=args.update_inventory_status,
        )
        host_dict["status"] = args.update_inventory_status

    with tempfile.TemporaryDirectory(prefix="oaw-deploy-") as tmp:
        tmp_bindings = Path(tmp) / "bindings.deploy.json"
        tmp_bindings.write_text(json.dumps(bindings, indent=2) + "\n", encoding="utf-8")
        staging = Path(
            args.staging
            or str(
                runtime_ops_root(request["runtime"])
                / "staging"
                / f"{forged['archetypeId']}-deploy"
            )
        )
        rc, receipt = run_materialize_all(
            runtime=request["runtime"],
            forged=forged_path,
            bindings=tmp_bindings,
            staging=staging,
            stamp=stamp,
        )
        bindings_out = (
            lineage_root()
            / "bindings"
            / f"bindings-{stamp}.json"
        )
        bindings_out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(tmp_bindings, bindings_out)

        lineage = build_lineage(
            request=request,
            forged=forged,
            placement_row=row,
            mediation_result=mediation_result,
            host=host_dict,
            bindings_path=str(bindings_out),
            adapter_receipt=str(receipt) if receipt else None,
            stamp=stamp,
            dry_run=False,
        )
        lineage_root().mkdir(parents=True, exist_ok=True)
        out = lineage_root() / f"lineage-{stamp}.json"
        out.write_text(json.dumps(lineage, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(lineage, indent=2))
        print(f"Lineage -> {out}", file=sys.stderr)
        return rc


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="MVP5 Track B managed-field deploy")
    p.add_argument("--request", required=True, help="deployment-request JSON")
    p.add_argument("--forged", help="Override forged path (default: request.forgedRef)")
    p.add_argument("--bindings", required=True, help="Adapter bindings JSON")
    p.add_argument(
        "--inventory",
        default=None,
    )
    p.add_argument("--hostname", help="Inventory hostname to assume")
    p.add_argument("--ip", help="Inventory IP to assume")
    p.add_argument(
        "--update-inventory-status",
        help="Optional: set inventory status after assume (e.g. IN_USE); does not add/retire rows",
    )
    p.add_argument(
        "--dry-run",
        action="store_true",
        help="Mediate + assume host + write lineage; skip materialize-all",
    )
    p.add_argument("--staging")
    p.add_argument("--artifact-stamp")
    args = p.parse_args(argv)
    if not args.inventory:
        args.inventory = str(compute_inventory_path())
    try:
        return deploy(args)
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
