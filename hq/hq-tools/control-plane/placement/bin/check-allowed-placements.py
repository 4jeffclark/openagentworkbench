#!/usr/bin/env python3
"""Check forged allowedPlacements against composed cast placement constraints."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_PLACEMENT = Path(__file__).resolve().parents[1]
_HQ_TOOLS = Path(__file__).resolve().parents[3]
if str(_PLACEMENT) not in sys.path:
    sys.path.insert(0, str(_PLACEMENT))
if str(_HQ_TOOLS) not in sys.path:
    sys.path.insert(0, str(_HQ_TOOLS))

from lib.paths import resolve_content  # noqa: E402
import cast_constraints as cc  # noqa: E402


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description="Forge allowed placements vs cast allowed* intersection"
    )
    p.add_argument("--forged", type=Path, required=True)
    p.add_argument(
        "--cast",
        type=Path,
        action="append",
        dest="casts",
        help="Cast JSON path (repeatable). Default: paths from provenance.casts",
    )
    p.add_argument("--out", type=Path, help="Write report JSON")
    args = p.parse_args(argv)

    forged = _load(args.forged)
    cast_paths: list[Path]
    if args.casts:
        cast_paths = list(args.casts)
    else:
        cast_paths = []
        for entry in (forged.get("provenance") or {}).get("casts") or []:
            rel = entry.get("path")
            if not rel:
                continue
            cast_paths.append(resolve_content(rel))

    if not cast_paths:
        print("no casts resolved", file=sys.stderr)
        return 2

    casts = [_load(path) for path in cast_paths]
    report = cc.check_catalog_against_casts(forged=forged, casts=casts)
    text = json.dumps(report, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    sys.stdout.write(text)
    return 0 if report["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
