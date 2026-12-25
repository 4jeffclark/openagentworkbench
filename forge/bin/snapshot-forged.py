#!/usr/bin/env python3
"""Snapshot a forged archetype directory to stamped filenames.

Writes:
  forged-agent-YYYYMMDDTHHMMSSZ.json
  commission-suite-YYYYMMDDTHHMMSSZ.json  (if present)

Does not remove or rename the stable pointers forged-agent.json / commission-suite.json.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

_HQ_TOOLS = Path(__file__).resolve().parents[2] / "hq" / "hq-tools"
if str(_HQ_TOOLS) not in sys.path:
    sys.path.insert(0, str(_HQ_TOOLS))
from lib.paths import hq_tools_root, instance_root  # noqa: E402

_SHARED = hq_tools_root() / "runtime-adapters" / "shared"
if str(_SHARED) not in sys.path:
    sys.path.insert(0, str(_SHARED))
import artifact_stamp as stamps  # noqa: E402

FORGED_ROOT = instance_root() / "forge" / "ops" / "agents-forged"


def snapshot(archetype_dir: Path, *, stamp: str | None = None) -> list[Path]:
    stamp = stamp or stamps.utc_stamp()
    written: list[Path] = []
    src = archetype_dir / "forged-agent.json"
    if not src.is_file():
        raise FileNotFoundError(f"missing {src}")
    dest = archetype_dir / stamps.stamped_filename("forged-agent", stamp)
    shutil.copy2(src, dest)
    written.append(dest)
    suite = archetype_dir / "commission-suite.json"
    if suite.is_file():
        dest_suite = archetype_dir / stamps.stamped_filename("commission-suite", stamp)
        shutil.copy2(suite, dest_suite)
        written.append(dest_suite)
    return written


def main() -> int:
    p = argparse.ArgumentParser(description="Snapshot forged artifacts with UTC stamp in filenames")
    p.add_argument(
        "archetype",
        help="Archetype directory name under forge/ops/agents-forged (e.g. baseline)",
    )
    p.add_argument(
        "--stamp",
        help="Optional stamp (YYYYMMDDTHHMMSSZ); default now UTC",
    )
    args = p.parse_args()
    arche = FORGED_ROOT / args.archetype
    if not arche.is_dir():
        print(f"Not a directory: {arche}", file=sys.stderr)
        return 2
    try:
        written = snapshot(arche, stamp=args.stamp)
    except FileNotFoundError as exc:
        print(exc, file=sys.stderr)
        return 2
    for path in written:
        print(path.relative_to(instance_root()).as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
