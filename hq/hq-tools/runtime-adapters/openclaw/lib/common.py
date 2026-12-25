"""Shared paths and IO for the OpenClaw MVP3.2 adapter."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ADAPTER_ROOT = Path(__file__).resolve().parents[1]
_HQ_TOOLS = Path(__file__).resolve().parents[3]
if str(_HQ_TOOLS) not in sys.path:
    sys.path.insert(0, str(_HQ_TOOLS))
from lib.paths import runtime_ops_root  # noqa: E402

# Workspace outputs live under the instance hq/ops tree (not the adapter package).
OUT_ROOT = runtime_ops_root("openclaw")
RECEIPTS_ROOT = OUT_ROOT / "receipts"


def load_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError(f"Expected object in {path}")
    return data


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not text.endswith("\n"):
        text += "\n"
    path.write_text(text, encoding="utf-8")
