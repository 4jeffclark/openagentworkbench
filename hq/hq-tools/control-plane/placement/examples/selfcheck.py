#!/usr/bin/env python3
"""Self-check Track A mediation + allowed/forbidden placements (no PyYAML required)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

_HERE = Path(__file__).resolve()
_HQ_TOOLS = _HERE.parents[3]
if str(_HQ_TOOLS) not in sys.path:
    sys.path.insert(0, str(_HQ_TOOLS))
sys.path.insert(0, str(_HERE.parents[1]))  # control-plane/placement
from lib.paths import hq_tools_root, resolve_content  # noqa: E402
import cast_constraints as cc  # noqa: E402
import mediate as mediation  # noqa: E402

TOOLS = hq_tools_root()


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def adapter_from_yaml_like(runtime: str) -> dict:
    if runtime == "openclaw":
        return {
            "name": "openclaw",
            "runtime": "openclaw",
            "operability": {"supported": ["managed"]},
            "featuresProvided": [
                "persistent_workspace",
                "scripted_chat",
                "config_file_materialization",
                "env_or_secretref_injection",
                "operator_web_ui",
                "operator_cli",
            ],
        }
    if runtime == "hermes":
        return {
            "name": "hermes",
            "runtime": "hermes",
            "operability": {"supported": ["managed"]},
            "featuresProvided": [
                "persistent_workspace",
                "scripted_chat",
                "config_file_materialization",
                "env_or_secretref_injection",
                "operator_cli",
            ],
        }
    if runtime == "cursor":
        return {
            "name": "cursor",
            "runtime": "cursor",
            "operability": {"supported": ["issued"]},
            "featuresProvided": [
                "persistent_workspace",
                "config_file_materialization",
                "env_or_secretref_injection",
            ],
        }
    raise ValueError(runtime)


def expect(name: str, result: dict, outcome: str) -> None:
    ok = result["outcome"] == outcome
    print(f"{'PASS' if ok else 'FAIL'}: {name} -> {result['outcome']} (want {outcome})")
    if not ok:
        print(json.dumps(result, indent=2))
        raise SystemExit(1)


def mediate_forged(forged, row_id, adapter, provider, *, forbidden=False):
    if forbidden:
        row, is_f = mediation.placement_by_id(forged, row_id)
        assert is_f
    else:
        row = mediation.allowed_placement_by_id(forged, row_id)
        is_f = False
    compat = forged.get("compatibility") or {}
    return mediation.mediate(
        placement_row=row,
        adapter=adapter,
        provider=provider,
        required_features=list(compat.get("minRuntimeFeatures") or []),
        feature_requirements=list(compat.get("featureRequirements") or []),
        archetype_id=forged.get("archetypeId"),
        forbidden=is_f or forbidden,
    )


def main() -> int:
    baseline = load(resolve_content("forge/ops/agents-forged/baseline/forged-agent.json"))
    hqops = load(resolve_content("forge/ops/agents-forged/hqops/forged-agent.json"))
    managed_infra = load(TOOLS / "deployment-providers/managed-infra/provider.json")
    gitkit = load(TOOLS / "deployment-providers/git-kit-issued/provider.json")

    expect(
        "openclaw+managed-infra field full (web UI + CLI)",
        mediate_forged(
            baseline,
            "oaw-managed-full-field",
            adapter_from_yaml_like("openclaw"),
            managed_infra,
        ),
        "compatible",
    )
    expect(
        "hermes+managed-infra field full (CLI satisfies anyOf)",
        mediate_forged(
            baseline,
            "oaw-managed-full-field",
            adapter_from_yaml_like("hermes"),
            managed_infra,
        ),
        "compatible",
    )
    expect(
        "cursor+managed-infra field (operability mismatch)",
        mediate_forged(
            baseline,
            "oaw-managed-full-field",
            adapter_from_yaml_like("cursor"),
            managed_infra,
        ),
        "incompatible",
    )

    expect(
        "cursor+git-kit issued degraded seat",
        mediate_forged(
            hqops,
            "hqops-customer-issued-degraded-seat",
            adapter_from_yaml_like("cursor"),
            gitkit,
        ),
        "compatible-with-approved-degradation",
    )
    expect(
        "openclaw+git-kit issued (operability mismatch)",
        mediate_forged(
            hqops,
            "hqops-customer-issued-degraded-seat",
            adapter_from_yaml_like("openclaw"),
            gitkit,
        ),
        "incompatible",
    )

    # exactlyOneOf web UI only — Hermes CLI-only should fail full fidelity
    web_only = dict(baseline)
    web_only["compatibility"] = {
        "minRuntimeFeatures": [
            "persistent_workspace",
            "scripted_chat",
            "config_file_materialization",
            "env_or_secretref_injection",
        ],
        "featureRequirements": [{"exactlyOneOf": ["operator_web_ui", "operator_cli"]}],
    }
    # OpenClaw provides BOTH — exactlyOneOf fails
    expect(
        "exactlyOneOf fails when OpenClaw provides both web UI and CLI",
        mediate_forged(
            web_only,
            "oaw-managed-full-field",
            adapter_from_yaml_like("openclaw"),
            managed_infra,
        ),
        "incompatible",
    )
    expect(
        "exactlyOneOf ok when Hermes provides only CLI",
        mediate_forged(
            web_only,
            "oaw-managed-full-field",
            adapter_from_yaml_like("hermes"),
            managed_infra,
        ),
        "compatible",
    )

    # allOf both surfaces — Hermes incompatible on full
    both = dict(baseline)
    both["compatibility"] = {
        "minRuntimeFeatures": [
            "persistent_workspace",
            "scripted_chat",
            "config_file_materialization",
            "env_or_secretref_injection",
        ],
        "featureRequirements": [{"allOf": ["operator_web_ui", "operator_cli"]}],
    }
    expect(
        "allOf web+CLI compatible on OpenClaw",
        mediate_forged(
            both,
            "oaw-managed-full-field",
            adapter_from_yaml_like("openclaw"),
            managed_infra,
        ),
        "compatible",
    )
    expect(
        "allOf web+CLI incompatible on Hermes full",
        mediate_forged(
            both,
            "oaw-managed-full-field",
            adapter_from_yaml_like("hermes"),
            managed_infra,
        ),
        "incompatible",
    )

    expect(
        "forbidden placement always incompatible",
        mediate_forged(
            baseline,
            "baseline-forbid-customer-issued-seat",
            adapter_from_yaml_like("cursor"),
            gitkit,
            forbidden=True,
        ),
        "incompatible",
    )
    print("all mediation self-checks passed")

    employee = load(resolve_content("foundry/ops/casts/oaw-employee-cast.json"))
    hqops_cast = load(resolve_content("foundry/ops/casts/oaw-hqops-cast.json"))
    for label, forged, casts in (
        ("baseline", baseline, [employee]),
        ("hqops", hqops, [employee, hqops_cast]),
    ):
        report = cc.check_catalog_against_casts(forged=forged, casts=casts)
        if not report["ok"]:
            print(f"FAIL: {label} allowed placements", json.dumps(report, indent=2))
            return 1
        print(f"PASS: {label} allowed placements satisfy cast constraints")

    print("all cast-constraint self-checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
