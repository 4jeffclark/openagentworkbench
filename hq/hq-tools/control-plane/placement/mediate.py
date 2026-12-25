#!/usr/bin/env python3
"""Placement compatibility mediation (MVP5.5).

allowed placement × adapter capability × provider feasibility → explicit outcome.
Forbidden placements always mediate to incompatible.
No silent degradation outside an allowed placement's licensed fidelity.
"""
from __future__ import annotations

from typing import Any

OUTCOME_COMPATIBLE = "compatible"
OUTCOME_DEGRADED = "compatible-with-approved-degradation"
OUTCOME_INCOMPATIBLE = "incompatible"

OPERABILITY_PROFILES = {
    "managed": {
        "commissionMode": "push",
        "hqCommissionDialogue": "allowed",
        "secretInject": "hq",
        "proof": "hq_observed",
    },
    "issued": {
        "commissionMode": "claim",
        "hqCommissionDialogue": "absent",
        "secretInject": "claim_time",
        "proof": "human_guided_or_attest",
    },
}


def operability_profile(hq_operability: str) -> dict[str, str]:
    try:
        return dict(OPERABILITY_PROFILES[hq_operability])
    except KeyError as exc:
        raise ValueError(f"unknown hqOperability: {hq_operability}") from exc


def _as_set(values: Any) -> set[str]:
    if not values:
        return set()
    return {str(v) for v in values}


def evaluate_feature_gaps(
    *,
    min_runtime_features: list[str] | None,
    feature_requirements: list[dict[str, Any]] | None,
    provided: set[str],
) -> tuple[list[str], list[str]]:
    """Return (unmet_feature_tokens, constraint_failure_messages)."""
    unmet: set[str] = set()
    failures: list[str] = []

    for feat in min_runtime_features or []:
        if feat not in provided:
            unmet.add(feat)

    for req in feature_requirements or []:
        if "anyOf" in req:
            options = _as_set(req["anyOf"])
            if not (options & provided):
                unmet |= options
                failures.append(f"anyOf unmet: need one of {sorted(options)}")
        elif "allOf" in req:
            need = _as_set(req["allOf"])
            missing = need - provided
            if missing:
                unmet |= missing
                failures.append(f"allOf unmet: missing {sorted(missing)}")
        elif "exactlyOneOf" in req:
            options = _as_set(req["exactlyOneOf"])
            have = options & provided
            if len(have) != 1:
                if not have:
                    unmet |= options
                failures.append(
                    f"exactlyOneOf unmet: want exactly one of {sorted(options)}, "
                    f"have {sorted(have)}"
                )
        else:
            failures.append(f"unknown featureRequirement shape: {req!r}")

    return sorted(unmet), failures


def mediate(
    *,
    placement_row: dict[str, Any],
    adapter: dict[str, Any],
    provider: dict[str, Any],
    required_features: list[str] | None = None,
    feature_requirements: list[dict[str, Any]] | None = None,
    archetype_id: str | None = None,
    runtime: str | None = None,
    forbidden: bool = False,
) -> dict[str, Any]:
    """Return a mediation-result shaped dict.

    If forbidden=True, outcome is always incompatible (author-declared forbid).
    """
    reasons: list[str] = []
    row_id = placement_row.get("rowId", "")
    tenancy = placement_row.get("infrastructureTenancy")
    operability = placement_row.get("hqOperability")
    fidelity = placement_row.get("capabilityFidelity")
    ux = placement_row.get("uxPresence")

    runtime_id = runtime or adapter.get("runtime") or adapter.get("name")
    provider_id = provider.get("name", "")

    if forbidden:
        reason = placement_row.get("reason") or "author-declared forbidden placement"
        reasons.append(f"forbidden placement: {reason}")
        return _result(
            OUTCOME_INCOMPATIBLE,
            row_id,
            runtime_id,
            provider_id,
            reasons,
            archetype_id=archetype_id,
            axes=_axes(tenancy, operability, fidelity, ux),
        )

    adapter_ops = _as_set((adapter.get("operability") or {}).get("supported"))
    if operability not in adapter_ops:
        reasons.append(
            f"adapter does not support hqOperability={operability!r} "
            f"(supported={sorted(adapter_ops)})"
        )
        return _result(
            OUTCOME_INCOMPATIBLE,
            row_id,
            runtime_id,
            provider_id,
            reasons,
            archetype_id=archetype_id,
            axes=_axes(tenancy, operability, fidelity, ux),
        )

    provider_tenancy = _as_set(provider.get("tenancySupported"))
    provider_ops = _as_set(provider.get("operabilitySupported"))
    if tenancy not in provider_tenancy:
        reasons.append(
            f"provider does not support infrastructureTenancy={tenancy!r} "
            f"(supported={sorted(provider_tenancy)})"
        )
    if operability not in provider_ops:
        reasons.append(
            f"provider does not support hqOperability={operability!r} "
            f"(supported={sorted(provider_ops)})"
        )
    if reasons:
        return _result(
            OUTCOME_INCOMPATIBLE,
            row_id,
            runtime_id,
            provider_id,
            reasons,
            archetype_id=archetype_id,
            axes=_axes(tenancy, operability, fidelity, ux),
        )

    provided = _as_set(adapter.get("featuresProvided"))
    unmet, req_failures = evaluate_feature_gaps(
        min_runtime_features=required_features,
        feature_requirements=feature_requirements,
        provided=provided,
    )
    licensed = _as_set(placement_row.get("licensedDegradations"))
    reasons.extend(req_failures)

    if not unmet and not req_failures:
        reasons.append(
            "adapter satisfies feature requirements; provider supports tenancy and operability"
        )
        return _result(
            OUTCOME_COMPATIBLE,
            row_id,
            runtime_id,
            provider_id,
            reasons,
            archetype_id=archetype_id,
            axes=_axes(tenancy, operability, fidelity, ux),
            unmet=[],
        )

    # exactlyOneOf can fail with surplus features (unmet empty) — still a gap
    if not unmet and req_failures:
        reasons.append(
            "featureRequirements failed without a licensable unmet feature token "
            "(e.g. exactlyOneOf surplus); incompatible"
        )
        return _result(
            OUTCOME_INCOMPATIBLE,
            row_id,
            runtime_id,
            provider_id,
            reasons,
            archetype_id=archetype_id,
            axes=_axes(tenancy, operability, fidelity, ux),
            unmet=[],
        )

    if fidelity == "full":
        reasons.append(
            "allowed placement licenses full fidelity but adapter leaves features unmet; "
            "no silent degradation outside an allowed placement"
        )
        reasons.append(f"unmetFeatures={unmet}")
        return _result(
            OUTCOME_INCOMPATIBLE,
            row_id,
            runtime_id,
            provider_id,
            reasons,
            archetype_id=archetype_id,
            axes=_axes(tenancy, operability, fidelity, ux),
            unmet=unmet,
        )

    if fidelity == "approved-degradation":
        unlicensed = sorted(set(unmet) - licensed)
        if unlicensed:
            reasons.append(
                "unmet features are not covered by placement licensedDegradations"
            )
            reasons.append(f"unmetFeatures={unmet}")
            reasons.append(f"unlicensedUnmet={unlicensed}")
            reasons.append(f"licensedDegradations={sorted(licensed)}")
            return _result(
                OUTCOME_INCOMPATIBLE,
                row_id,
                runtime_id,
                provider_id,
                reasons,
                archetype_id=archetype_id,
                axes=_axes(tenancy, operability, fidelity, ux),
                unmet=unmet,
            )
        applied = sorted(set(unmet) & licensed)
        reasons.append(
            "adapter×provider feasible under allowed placement approved degradation"
        )
        reasons.append(f"licensedDegradationsApplied={applied}")
        return _result(
            OUTCOME_DEGRADED,
            row_id,
            runtime_id,
            provider_id,
            reasons,
            archetype_id=archetype_id,
            axes=_axes(tenancy, operability, fidelity, ux),
            unmet=unmet,
            licensed_applied=applied,
        )

    reasons.append(f"unknown capabilityFidelity={fidelity!r}")
    return _result(
        OUTCOME_INCOMPATIBLE,
        row_id,
        runtime_id,
        provider_id,
        reasons,
        archetype_id=archetype_id,
        axes=_axes(tenancy, operability, fidelity, ux),
        unmet=unmet,
    )


def _axes(tenancy, operability, fidelity, ux) -> dict[str, Any]:
    axes: dict[str, Any] = {
        "infrastructureTenancy": tenancy,
        "hqOperability": operability,
    }
    if fidelity:
        axes["capabilityFidelity"] = fidelity
    if ux:
        axes["uxPresence"] = ux
    return axes


def _result(
    outcome: str,
    placement_row_id: str,
    runtime: str | None,
    provider: str,
    reasons: list[str],
    *,
    archetype_id: str | None = None,
    axes: dict[str, Any] | None = None,
    unmet: list[str] | None = None,
    licensed_applied: list[str] | None = None,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "schemaVersion": "0.1.0",
        "outcome": outcome,
        "placementRowId": placement_row_id,
        "runtime": runtime,
        "provider": provider,
        "reasons": reasons,
    }
    if archetype_id:
        result["archetypeId"] = archetype_id
    if axes:
        result["resolvedAxes"] = axes
    if unmet is not None:
        result["unmetFeatures"] = unmet
    if licensed_applied is not None:
        result["licensedDegradationsApplied"] = licensed_applied
    return result


def allowed_placement_by_id(forged: dict[str, Any], row_id: str) -> dict[str, Any]:
    for row in forged.get("allowedPlacements") or []:
        if row.get("rowId") == row_id:
            return row
    raise KeyError(f"allowed placement not found: {row_id}")


def forbidden_placement_by_id(forged: dict[str, Any], row_id: str) -> dict[str, Any]:
    for row in forged.get("forbiddenPlacements") or []:
        if row.get("rowId") == row_id:
            return row
    raise KeyError(f"forbidden placement not found: {row_id}")


def placement_by_id(
    forged: dict[str, Any], row_id: str
) -> tuple[dict[str, Any], bool]:
    """Return (row, forbidden). Prefers allowed list; then forbidden."""
    for row in forged.get("allowedPlacements") or []:
        if row.get("rowId") == row_id:
            return row, False
    for row in forged.get("forbiddenPlacements") or []:
        if row.get("rowId") == row_id:
            return row, True
    raise KeyError(f"placement row not found in allowed or forbidden: {row_id}")


# Back-compat aliases during Track A rename
catalog_row_by_id = allowed_placement_by_id
