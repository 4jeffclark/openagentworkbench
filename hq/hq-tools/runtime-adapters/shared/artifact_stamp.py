"""UTC stamps for forge/staging artifact filenames (MVP4 procedural convention).

Staging directories:  {label}-{YYYYMMDDTHHMMSSZ}/
Provenance copies:  forged-agent-{stamp}.json, commission-suite-{stamp}.json
Remote-facing workspace files (SOUL.md, AGENTS.md, …) keep stable names.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

# e.g. 20260723T213045Z
_STAMP_RE = re.compile(r"^\d{8}T\d{6}Z$")
_TRAILING_STAMP_RE = re.compile(r"-\d{8}T\d{6}Z$")


def utc_stamp(when: datetime | None = None) -> str:
    dt = when or datetime.now(timezone.utc)
    return dt.strftime("%Y%m%dT%H%M%SZ")


def has_trailing_stamp(name: str) -> bool:
    return bool(_TRAILING_STAMP_RE.search(name))


def stamped_filename(stem: str, stamp: str, suffix: str = ".json") -> str:
    """e.g. forged-agent + stamp + .json -> forged-agent-20260723T213045Z.json"""
    if stem.endswith(suffix):
        stem = stem[: -len(suffix)]
    return f"{stem}-{stamp}{suffix}"


def resolve_staging_dir(staging_arg: str | Path, *, stamp: str | None = None) -> Path:
    """Append -{stamp} to the final path component unless already stamped.

    Examples:
      out/staging/baseline-agent-host-01
        -> out/staging/baseline-agent-host-01-20260723T213045Z
      out/staging/baseline-agent-host-01-20260723T213045Z
        -> unchanged
    """
    path = Path(staging_arg)
    stamp = stamp or utc_stamp()
    if has_trailing_stamp(path.name):
        return path
    return path.parent / f"{path.name}-{stamp}"


def stamp_from_staging(path: Path) -> str | None:
    m = _TRAILING_STAMP_RE.search(path.name)
    if not m:
        return None
    return m.group(0).lstrip("-")
