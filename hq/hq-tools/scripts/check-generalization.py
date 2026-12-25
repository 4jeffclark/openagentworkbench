#!/usr/bin/env python3
"""Fail if lab-leak tokens remain anywhere in the OS tree.

Needles (matched case-insensitively):

  teamfoundry
  tfy
  myfirstprojects.pac
  AgentsProjectsShare
  ~/src/teamfoundry.ai

This script's own NEEDLES / docstring are excluded so the guard can name the
tokens it forbids. Stdlib only.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

_HQ_TOOLS = Path(__file__).resolve().parents[1]
if str(_HQ_TOOLS) not in sys.path:
    sys.path.insert(0, str(_HQ_TOOLS))
from lib.paths import os_root  # noqa: E402

NEEDLES = (
    "teamfoundry",
    "tfy",
    "myfirstprojects.pac",
    "agentsprojectsshare",
    "~/src/teamfoundry.ai",
)

SKIP_DIR_NAMES = {".git", "__pycache__", ".venv", "node_modules", ".pytest_cache"}

# Only this file may mention the needles (its own pattern definitions).
ALLOW_FILES = {
    "hq/hq-tools/scripts/check-generalization.py",
}


def _allowed(rel: str) -> bool:
    return rel.replace("\\", "/") in ALLOW_FILES


def _is_text(path: Path) -> bool:
    try:
        data = path.read_bytes()
    except OSError:
        return False
    if b"\0" in data[:8192]:
        return False
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return True


def _hits(text: str) -> list[tuple[int, str, str]]:
    found: list[tuple[int, str, str]] = []
    lowered = text.lower()
    lines = text.splitlines()
    for needle in NEEDLES:
        start = 0
        while True:
            idx = lowered.find(needle, start)
            if idx < 0:
                break
            line_no = lowered.count("\n", 0, idx) + 1
            snippet = lines[line_no - 1].strip() if 0 < line_no <= len(lines) else ""
            found.append((line_no, needle, snippet[:160]))
            start = idx + len(needle)
    return found


def main() -> int:
    root = os_root()
    leaks: list[str] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIR_NAMES]
        for name in filenames:
            path = Path(dirpath) / name
            rel = path.relative_to(root).as_posix()
            if _allowed(rel):
                continue
            if not _is_text(path):
                continue
            text = path.read_text(encoding="utf-8")
            for line_no, needle, snippet in _hits(text):
                leaks.append(f"{rel}:{line_no}: {needle!r} :: {snippet}")
    if leaks:
        print(f"FAIL: {len(leaks)} lab-leak hit(s):")
        for row in leaks:
            print(f"  {row}")
        return 1
    print("PASS: no lab-leak tokens in the OS tree")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
