"""OAW OS vs instance layout helpers.

Open Agent Workbench (this repository) is the OS: foundry/forge/hq frameworks,
schemas, and hq-tools. It has no operator instance state. Portable Agent
Commons (PAC) lives in the standalone public repository portableagentcommons.

An instance repository holds operator content: casts, forged definitions,
inventory, bindings, lineage, and receipts.

Discovery — environment variables win, then walk-up from the caller and cwd:

  OAW_OS_ROOT         directory containing oaw.os.yaml
  OAW_INSTANCE_ROOT   directory containing oaw.instance.yaml

A combined checkout (both marker files in one tree, or instance folders under
the OS tree) is valid. Tools that need instance data raise if none is found.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

OS_MARKER = "oaw.os.yaml"
INSTANCE_MARKER = "oaw.instance.yaml"
ENV_OS = "OAW_OS_ROOT"
ENV_INSTANCE = "OAW_INSTANCE_ROOT"


def _walk_for(marker: str, start: Path) -> Path | None:
    p = start.resolve()
    for d in [p, *p.parents]:
        if (d / marker).is_file():
            return d
    return None


def _env_dir(name: str) -> Path | None:
    raw = (os.environ.get(name) or "").strip()
    if not raw:
        return None
    path = Path(raw).expanduser().resolve()
    if not path.is_dir():
        raise RuntimeError(f"{name} is set but is not a directory: {path}")
    return path


def os_root(start: Path | None = None) -> Path:
    env = _env_dir(ENV_OS)
    if env is not None:
        return env
    here = start.resolve() if start is not None else Path(__file__).resolve()
    found = _walk_for(OS_MARKER, here) or _walk_for(OS_MARKER, Path.cwd())
    if found is not None:
        return found
    # Combined / legacy fallback: hq-tools + foundry schemas, no instance required.
    for origin in (here, Path.cwd()):
        for d in [origin, *origin.parents]:
            if (d / "hq" / "hq-tools").is_dir() and (d / "foundry" / "schemas").is_dir():
                return d
    raise RuntimeError(
        "OAW OS root not found. Set OAW_OS_ROOT or place oaw.os.yaml at the OS checkout root."
    )


def maybe_instance_root(start: Path | None = None) -> Path | None:
    env = _env_dir(ENV_INSTANCE)
    if env is not None:
        return env
    here = start.resolve() if start is not None else Path(__file__).resolve()
    found = (
        _walk_for(INSTANCE_MARKER, Path.cwd())
        or _walk_for(INSTANCE_MARKER, here)
    )
    if found is not None:
        return found
    try:
        osr = os_root(start)
    except RuntimeError:
        osr = None
    if osr is not None:
        if (osr / INSTANCE_MARKER).is_file():
            return osr
        if (osr / "foundry" / "ops" / "casts").is_dir() and (
            osr / "forge" / "ops" / "agents-forged"
        ).is_dir():
            return osr
    return None


def instance_root(start: Path | None = None) -> Path:
    found = maybe_instance_root(start)
    if found is not None:
        return found
    raise RuntimeError(
        "OAW instance root not found. Set OAW_INSTANCE_ROOT or place "
        "oaw.instance.yaml at the instance checkout root."
    )


def instance_name(start: Path | None = None) -> str:
    """Operator brand from oaw.instance.yaml top-level `name`.

    Falls back to ``Open Agent Workbench`` when no instance is present so
    OS-only rendering still produces a clean brand string.
    """
    root = maybe_instance_root(start)
    if root is None:
        return "Open Agent Workbench"
    marker = root / INSTANCE_MARKER
    if marker.is_file():
        for line in marker.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if s.startswith("#") or not s:
                continue
            if s.startswith("name:"):
                value = s.split(":", 1)[1].strip().strip("\"'")
                if value:
                    return value
    return root.name or "Open Agent Workbench"


def instance_brand_phrase(start: Path | None = None) -> str:
    """``a|an {instance_name}`` for renderer prose."""
    name = instance_name(start)
    article = "an" if name[:1].lower() in "aeiou" else "a"
    return f"{article} {name}"


def repo_root(start: Path | None = None) -> Path:
    """Backward-compatible alias for the OS root (not the instance)."""
    return os_root(start)


def hq_root(start: Path | None = None) -> Path:
    return os_root(start) / "hq"


def hq_tools_root(start: Path | None = None) -> Path:
    return hq_root(start) / "hq-tools"


def testdata_root(start: Path | None = None) -> Path:
    return hq_tools_root(start) / "testdata"


def ops_root(start: Path | None = None) -> Path:
    return instance_root(start) / "hq" / "ops"


def lineage_root(start: Path | None = None) -> Path:
    return ops_root(start) / "lineage"


def runtime_ops_root(runtime: str, start: Path | None = None) -> Path:
    return ops_root(start) / "runtime" / runtime


def compute_inventory_path(start: Path | None = None) -> Path:
    return ops_root(start) / "compute" / "compute-inventory.csv"


def resolve_content(rel: str | Path, start: Path | None = None) -> Path:
    """Resolve instance content, falling back to OS testdata fixtures.

    Relative paths are tried in order: as given (cwd), instance root, testdata.
    """
    p = Path(rel)
    if p.is_file():
        return p.resolve()
    inst = maybe_instance_root(start)
    if inst is not None:
        cand = inst / p
        if cand.is_file():
            return cand.resolve()
    td = testdata_root(start) / p
    if td.is_file():
        return td.resolve()
    raise FileNotFoundError(
        f"content not found: {p} (set OAW_INSTANCE_ROOT or use hq-tools/testdata)"
    )


def add_hq_tools_to_syspath(start: Path | None = None) -> Path:
    """Ensure hq-tools is on sys.path. Safe to call from any OS or instance script."""
    here = start.resolve() if start is not None else Path(__file__).resolve()
    for d in [here, *here.parents]:
        if (d / "lib" / "paths.py").is_file() and (d / "control-plane").is_dir():
            if str(d) not in sys.path:
                sys.path.insert(0, str(d))
            return d
        nested = d / "hq" / "hq-tools"
        if (nested / "lib" / "paths.py").is_file():
            if str(nested) not in sys.path:
                sys.path.insert(0, str(nested))
            return nested
    env = _env_dir(ENV_OS)
    if env is not None:
        nested = env / "hq" / "hq-tools"
        if (nested / "lib" / "paths.py").is_file():
            if str(nested) not in sys.path:
                sys.path.insert(0, str(nested))
            return nested
    raise RuntimeError("OAW hq-tools not found; set OAW_OS_ROOT")


def main() -> int:
    osr = os_root()
    inst = maybe_instance_root()
    print(f"os_root={osr}")
    print(f"instance_root={inst if inst is not None else '(none)'}")
    print(f"instance_name={instance_name()}")
    print(f"hq_tools_root={hq_tools_root()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
