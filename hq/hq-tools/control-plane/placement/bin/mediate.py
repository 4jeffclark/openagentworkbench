#!/usr/bin/env python3
"""CLI: mediate a forged placement row against adapter + provider manifests."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_PLACEMENT = Path(__file__).resolve().parents[1]
if str(_PLACEMENT) not in sys.path:
    sys.path.insert(0, str(_PLACEMENT))

import mediate as mediation  # noqa: E402


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _load_yaml(path: Path) -> dict:
    try:
        import yaml  # type: ignore
    except ImportError as exc:
        raise SystemExit(
            "PyYAML is required to load adapter.yaml. "
            "Install pyyaml or pass a JSON adapter manifest."
        ) from exc
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _load_manifest(path: Path) -> dict:
    if path.suffix.lower() in {".yaml", ".yml"}:
        return _load_yaml(path)
    return _load_json(path)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="MVP5.5 placement compatibility mediation")
    p.add_argument("--forged", type=Path, required=True, help="forged-agent.json")
    p.add_argument("--row", required=True, help="allowed or forbidden placement rowId")
    p.add_argument("--adapter", type=Path, required=True, help="adapter.yaml or JSON")
    p.add_argument("--provider", type=Path, required=True, help="provider.json")
    p.add_argument("--out", type=Path, help="write mediation result JSON")
    args = p.parse_args(argv)

    forged = _load_json(args.forged)
    row, forbidden = mediation.placement_by_id(forged, args.row)
    adapter = _load_manifest(args.adapter)
    provider = _load_json(args.provider)
    required = list(
        (forged.get("compatibility") or {}).get("minRuntimeFeatures") or []
    )
    feature_requirements = list(
        (forged.get("compatibility") or {}).get("featureRequirements") or []
    )
    result = mediation.mediate(
        placement_row=row,
        adapter=adapter,
        provider=provider,
        required_features=required,
        feature_requirements=feature_requirements,
        archetype_id=forged.get("archetypeId"),
        runtime=adapter.get("runtime"),
        forbidden=forbidden,
    )
    text = json.dumps(result, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    sys.stdout.write(text)
    return 0 if result["outcome"] != mediation.OUTCOME_INCOMPATIBLE else 2


if __name__ == "__main__":
    raise SystemExit(main())
