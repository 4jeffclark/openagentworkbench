#!/usr/bin/env python3
"""Cast placement constraints → Forge catalog intersection (MVP5 ownership refine).

Casts may declare optional placement.allowed* sets. Forge allowedPlacements rows
must satisfy the intersection of those sets unless provenance.placementOverride
is present with waivedAxes covering the violation.
"""
from __future__ import annotations

from typing import Any

# cast allowed* key → allowed-placement row field
_AXIS_MAP = {
    "allowedOperability": "hqOperability",
    "allowedTenancy": "infrastructureTenancy",
    "allowedUxPresence": "uxPresence",
}


def intersect_cast_constraints(casts: list[dict[str, Any]]) -> dict[str, set[str]]:
    """Return intersection of cast placement.allowed* sets (only axes that appear)."""
    out: dict[str, set[str]] = {}
    for cast_key in _AXIS_MAP:
        sets: list[set[str]] = []
        for cast in casts:
            placement = cast.get("placement") or {}
            vals = placement.get(cast_key)
            if vals:
                sets.append({str(v) for v in vals})
        if sets:
            out[cast_key] = set.intersection(*sets)
    return out


def row_violations(
    row: dict[str, Any], constraints: dict[str, set[str]]
) -> list[tuple[str, str]]:
    """Return (row_axis, message) violations for one allowed-placement row."""
    violations: list[tuple[str, str]] = []
    for cast_key, row_key in _AXIS_MAP.items():
        if cast_key not in constraints:
            continue
        allowed = constraints[cast_key]
        if not allowed:
            violations.append(
                (
                    row_key,
                    f"{row_key}: cast intersection of {cast_key} is empty "
                    "(composed casts disagree; fix casts or override)",
                )
            )
            continue
        value = row.get(row_key)
        if value is None:
            if row_key == "uxPresence":
                violations.append(
                    (
                        row_key,
                        f"{row_key}: cast intersection requires one of "
                        f"{sorted(allowed)} but row omits uxPresence",
                    )
                )
            continue
        if value not in allowed:
            violations.append(
                (
                    row_key,
                    f"{row_key}={value!r} not in cast intersection "
                    f"{cast_key}={sorted(allowed)}",
                )
            )
    return violations


def check_catalog_against_casts(
    *,
    forged: dict[str, Any],
    casts: list[dict[str, Any]],
) -> dict[str, Any]:
    """Validate forged allowedPlacements against cast constraint intersection."""
    constraints = intersect_cast_constraints(casts)
    empty = [k for k, v in constraints.items() if not v]
    override = (forged.get("provenance") or {}).get("placementOverride")
    waived = set((override or {}).get("waivedAxes") or [])

    row_results: list[dict[str, Any]] = []
    warnings: list[str] = []
    all_ok = True

    for row in forged.get("allowedPlacements") or []:
        viol = row_violations(row, constraints)
        effective: list[str] = []
        for axis, message in viol:
            if override and axis in waived:
                warnings.append(
                    f"row {row.get('rowId')}: waived {axis} via "
                    f"placementOverride ({(override or {}).get('reason')})"
                )
                continue
            effective.append(message)
        row_ok = not effective
        if not row_ok:
            all_ok = False
        row_results.append(
            {
                "rowId": row.get("rowId"),
                "ok": row_ok,
                "violations": effective,
            }
        )

    if empty and not override:
        all_ok = False
        warnings.append(
            "empty cast placement intersection on: " + ", ".join(empty)
        )

    if override and all(r["ok"] for r in row_results):
        applied = any("waived" in w for w in warnings)
        if not applied:
            warnings.append(
                "placementOverride present but unused "
                f"(reason={override.get('reason')!r})"
            )

    return {
        "ok": all_ok,
        "archetypeId": forged.get("archetypeId"),
        "constraints": {k: sorted(v) for k, v in constraints.items()},
        "emptyIntersections": empty,
        "rowResults": row_results,
        "override": override,
        "warnings": warnings,
    }
