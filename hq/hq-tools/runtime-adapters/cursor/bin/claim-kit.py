#!/usr/bin/env python3
"""Claim a commission kit into a vanilla Cursor project (MVP5.14).

Refuses OAW OS or instance monorepo overlays. Does not inject secret values.

Example:

  python hq/hq-tools/runtime-adapters/cursor/bin/claim-kit.py \\
    --kit hq/ops/runtime/cursor/kits/... \\
    --target /path/to/vanilla-cursor-project
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path


def looks_like_combined_monorepo(target: Path) -> bool:
    markers = [
        target / "oaw.os.yaml",
        target / "oaw.instance.yaml",
        target / "forge" / "ops" / "agents-forged",
        target / "hq" / "hq-tools",
        target / "docs" / "Open-Agent-Workbench-Product-Documentation.md",
    ]
    return sum(1 for m in markers if m.exists()) >= 2


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Claim Cursor commission kit into vanilla project")
    p.add_argument("--kit", required=True, help="Local kit directory (GitHub clone path also ok)")
    p.add_argument("--target", required=True, help="Vanilla Cursor project root")
    p.add_argument(
        "--allow-monorepo-overlay",
        action="store_true",
        help="Dangerous escape hatch — MVP5.14 forbids overlay by default",
    )
    args = p.parse_args(argv)

    kit = Path(args.kit)
    target = Path(args.target)
    if not (kit / "lock.json").is_file():
        print("error: kit missing lock.json", file=sys.stderr)
        return 2
    if not target.is_dir():
        target.mkdir(parents=True, exist_ok=True)
    if looks_like_combined_monorepo(target) and not args.allow_monorepo_overlay:
        print(
            "error: target looks like an OAW OS or instance monorepo; "
            "claim into a separate vanilla Cursor project (MVP5.14)",
            file=sys.stderr,
        )
        return 2

    lock = json.loads((kit / "lock.json").read_text(encoding="utf-8"))
    # Copy projections (including .cursor/rules)
    proj = kit / "projections"
    for src in proj.rglob("*"):
        if src.is_file():
            dest = target / src.relative_to(proj)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)

    # Operator docs + secret refs (refs only)
    for name in ("CLAIM.md", "secret-refs.json", "forged-agent.json"):
        src = kit / name
        if src.is_file():
            shutil.copy2(src, target / name)
    smoke = kit / "prove" / "HUMAN-GUIDED-SMOKE.md"
    if smoke.is_file():
        dest = target / "prove" / "HUMAN-GUIDED-SMOKE.md"
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(smoke, dest)

    receipt_dir = target / ".oaw"
    receipt_dir.mkdir(parents=True, exist_ok=True)
    receipt = {
        "schemaVersion": "0.1.0",
        "kind": "issued_seat_claim_receipt",
        "claimedAt": datetime.now(timezone.utc).isoformat(),
        "instanceId": lock.get("instanceId"),
        "archetypeId": lock.get("archetypeId"),
        "selectedPlacementRowId": lock.get("selectedPlacementRowId"),
        "resolvedAxes": lock.get("resolvedAxes"),
        "contentHash": lock.get("contentHash"),
        "resolvedCommit": lock.get("resolvedCommit"),
        "repoUrl": lock.get("repoUrl"),
        "kitSource": str(kit.resolve()),
        "secretInject": "claim_time_pending",
        "proof": "human_guided_pending",
        "notes": "Human-guided smoke required. Secret values must be injected out of band.",
    }
    (receipt_dir / "claim-receipt.json").write_text(
        json.dumps(receipt, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(receipt, indent=2))
    print(f"Claimed into {target}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
