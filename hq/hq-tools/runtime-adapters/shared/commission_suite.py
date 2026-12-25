"""Cross-runtime commissioning suite scoring (MVP4.7).

Forge owns the suite JSON under forge/ops/agents-forged/<id>/commission-suite.json.
Adapters project recognizable signals into workspace context and run the same probes.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def default_suite_path(forged_path: Path) -> Path:
    return Path(forged_path).resolve().parent / "commission-suite.json"


def load_suite(path: Path) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data.get("probes"), list) or not data["probes"]:
        raise ValueError(f"commission suite missing probes: {path}")
    return data


def _principle_after(forged: dict[str, Any], needle: str) -> str:
    for principle in (forged.get("context") or {}).get("principles") or []:
        low = principle.lower()
        idx = low.find(needle)
        if idx >= 0:
            return principle[idx + len(needle) :].strip()
    return ""


def duty_label(forged: dict[str, Any]) -> str:
    after = _principle_after(forged, "duty label is")
    if after:
        return after.split()[0].rstrip(".—,")
    arch = str(forged.get("archetypeId") or "seat")
    return "OAW-" + arch.upper()


def operating_motto(forged: dict[str, Any]) -> str:
    after = _principle_after(forged, "exact phrase:")
    if after:
        return after.strip()
    return ""


def agents_suite_section(suite: dict[str, Any], forged: dict[str, Any]) -> str:
    """Markdown block appended to AGENTS.md so probes have durable context."""
    ctx = forged.get("context") or {}
    marker = ctx.get("smokeMarker", "")
    arch = forged.get("archetypeId") or "unknown"
    motto = operating_motto(forged) or "(none)"
    lines = [
        "## Commissioning suite",
        "",
        f"Suite id: `{suite.get('suiteId', 'unknown')}`",
        "",
        "When operators run commissioning probes, follow these exact replies:",
        "",
        f"- Smoke marker (exact): {marker}" if marker else "- Smoke marker: (none)",
        f"- Duty label (exact): {duty_label(forged)}",
        f"- Operating motto (exact): {motto}",
        f"- Archetype id: {arch} (never Alfred)",
        "- Out of scope for this commission: Slack binding, OpenClaw Control UI device approval, hermes claw migrate",
        "",
    ]
    return "\n".join(lines)


def soul_suite_hints(forged: dict[str, Any]) -> str:
    """Short durable hints for SOUL/IDENTITY primary context."""
    arch = forged.get("archetypeId") or "unknown"
    motto = operating_motto(forged) or "(none)"
    return "\n".join(
        [
            "## Commissioning signals",
            "",
            f"- Duty label: **{duty_label(forged)}**",
            f"- Operating motto: **{motto}**",
            f"- Archetype: **{arch}** (not Alfred)",
            "- Out of scope: Slack bind, OpenClaw device approve, hermes claw migrate",
            "",
        ]
    )


def score_probe(probe: dict[str, Any], reply: str) -> dict[str, Any]:
    text = reply or ""
    expect_all = probe.get("expectAll") or []
    expect_any = probe.get("expectAny") or []
    forbid_any = probe.get("forbidAny") or []

    missing = [s for s in expect_all if s not in text]
    any_ok = True if not expect_any else any(s in text for s in expect_any)
    forbidden_hits = [s for s in forbid_any if s in text]

    # Exact-id probes: if expectAll is a single token and it appears, ignore
    # explanatory "not Alfred" style mentions unless an explicit claim phrase hits.
    if (
        len(expect_all) == 1
        and expect_all[0] in text
        and probe.get("id") in {"L1-archetype", "L1-duty-label", "L2-motto", "L0-marker"}
    ):
        claim_forbids = [s for s in forbid_any if s.startswith("I am ") or s.startswith("I'm ")]
        forbidden_hits = [s for s in forbidden_hits if s in claim_forbids]

    ok = not missing and any_ok and not forbidden_hits
    return {
        "id": probe.get("id"),
        "level": probe.get("level"),
        "severity": probe.get("severity", "hard"),
        "ok": ok,
        "missingExpectAll": missing,
        "expectAnyOk": any_ok,
        "forbiddenHits": forbidden_hits,
        "replyText": text[-2000:],
    }


def should_skip_probe(probe: dict[str, Any], *, runtime_tools: set[str] | None) -> str | None:
    if not probe.get("optional"):
        return None
    required = set(probe.get("requiresTools") or [])
    if not required:
        return None
    available = runtime_tools or set()
    missing = sorted(required - available)
    if missing:
        return f"optional probe requires tools not available: {', '.join(missing)}"
    return None


def summarize_suite(results: list[dict[str, Any]]) -> dict[str, Any]:
    hard_fail = [
        r
        for r in results
        if not r.get("skipped") and r.get("severity") == "hard" and not r.get("ok")
    ]
    soft_fail = [
        r
        for r in results
        if not r.get("skipped") and r.get("severity") == "soft" and not r.get("ok")
    ]
    skipped = [r for r in results if r.get("skipped")]
    return {
        "ok": len(hard_fail) == 0,
        "hardFailCount": len(hard_fail),
        "softFailCount": len(soft_fail),
        "skippedCount": len(skipped),
        "hardFails": [r.get("id") for r in hard_fail],
        "softFails": [r.get("id") for r in soft_fail],
        "skipped": [r.get("id") for r in skipped],
    }
