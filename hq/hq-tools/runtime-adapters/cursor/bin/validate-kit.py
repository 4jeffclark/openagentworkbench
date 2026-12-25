#!/usr/bin/env python3
"""Validate a Cursor commission kit layout (MVP5.11)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REQUIRED = [
    "lock.json",
    "CLAIM.md",
    "secret-refs.json",
    "forged-agent.json",
    "projections/IDENTITY.md",
    "projections/AGENTS.md",
    "prove/HUMAN-GUIDED-SMOKE.md",
]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Validate commission kit")
    p.add_argument("--kit", required=True)
    args = p.parse_args(argv)
    kit = Path(args.kit)
    missing = [rel for rel in REQUIRED if not (kit / rel).is_file()]
    if missing:
        print(json.dumps({"ok": False, "missing": missing}, indent=2))
        return 2
    lock = json.loads((kit / "lock.json").read_text(encoding="utf-8"))
    if lock.get("kind") != "commission_kit_lock":
        print(json.dumps({"ok": False, "error": "bad lock.kind"}, indent=2))
        return 2
    # Secret values must not appear as obvious plaintext blobs in projections
    for path in (kit / "projections").rglob("*"):
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace").lower()
        for bad in ("sk-", "api_key=", "bearer ", "password="):
            if bad in text:
                print(
                    json.dumps(
                        {"ok": False, "error": f"possible secret material in {path}"},
                        indent=2,
                    )
                )
                return 2
    print(json.dumps({"ok": True, "instanceId": lock.get("instanceId")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
