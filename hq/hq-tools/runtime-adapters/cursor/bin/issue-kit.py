#!/usr/bin/env python3
"""Cursor adapter: issue a commission kit (MVP5.11 / materializeFiles sink).

Example:

  python hq/hq-tools/runtime-adapters/cursor/bin/issue-kit.py \\
    --forged forge/ops/agents-forged/hqops/forged-agent.json \\
    --bindings hq/hq-tools/runtime-adapters/cursor/bindings/hqops.claim.example.json \\
    --placement-row hqops-customer-issued-degraded-seat \\
    --out hq/ops/runtime/cursor/kits/hqops-example
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_HQ_TOOLS = Path(__file__).resolve().parents[3]
if str(_HQ_TOOLS) not in sys.path:
    sys.path.insert(0, str(_HQ_TOOLS))
from lib.paths import hq_tools_root  # noqa: E402

_LIB = Path(__file__).resolve().parents[1] / "lib"
_SHARED = hq_tools_root() / "runtime-adapters" / "shared"
for p in (_LIB, _SHARED):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import artifact_stamp as stamps  # noqa: E402
import render as kit_render  # noqa: E402


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def axes_from_forged(forged: dict, row_id: str) -> dict:
    for row in forged.get("allowedPlacements") or []:
        if row.get("rowId") == row_id:
            axes = {
                "infrastructureTenancy": row.get("infrastructureTenancy"),
                "hqOperability": row.get("hqOperability"),
                "capabilityFidelity": row.get("capabilityFidelity"),
            }
            if row.get("uxPresence") is not None:
                axes["uxPresence"] = row["uxPresence"]
            if row.get("licensedDegradations"):
                axes["licensedDegradations"] = list(row["licensedDegradations"])
            return axes
    raise SystemExit(f"allowed placement not found: {row_id}")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Issue Cursor commission kit (local staging)")
    p.add_argument("--forged", required=True)
    p.add_argument("--bindings", required=True)
    p.add_argument("--placement-row", required=True)
    p.add_argument("--instance-id", help="Default: archetype-stamp")
    p.add_argument("--out", required=True, help="Kit output directory")
    p.add_argument("--request", help="Optional deployment-request JSON for inference")
    p.add_argument("--artifact-stamp")
    args = p.parse_args(argv)

    forged = _load(Path(args.forged))
    bindings = _load(Path(args.bindings))
    request = _load(Path(args.request)) if args.request else None
    stamp = args.artifact_stamp or stamps.utc_stamp()
    instance_id = args.instance_id or f"{forged['archetypeId']}-{stamp.lower()}"
    axes = axes_from_forged(forged, args.placement_row)
    out = Path(args.out)
    if not stamps.has_trailing_stamp(out.name):
        out = out.parent / f"{out.name}-{stamp}"

    lock = kit_render.render_kit(
        forged=forged,
        bindings=bindings,
        kit_dir=out,
        instance_id=instance_id,
        placement_row_id=args.placement_row,
        resolved_axes=axes,
        artifact_stamp=stamp,
        request=request,
    )
    print(json.dumps({"kitDir": str(out), "lock": lock}, indent=2))
    print(f"Kit staged -> {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
