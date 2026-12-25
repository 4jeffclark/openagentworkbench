#!/usr/bin/env python3
"""interview-agents — comparative multi-runtime commissioning interview.

Run from repo root (typically on hq-host). Default reports land under
hq/ops/health-checks/ with a UTC stamp in the filename:

  python3 hq/hq-tools/runtime-adapters/shared/bin/interview-agents.py \\
    --forged forge/ops/agents-forged/baseline/forged-agent.json \\
    --agent openclaw:agent-host-01=hq/hq-tools/runtime-adapters/openclaw/bindings/hq-host.local.agent-host-01.baseline.json \\
    --agent hermes:runtime-01=hq/hq-tools/runtime-adapters/hermes/bindings/hq-host.local.runtime-01.baseline.json \\
    --include-host agent-host-01,runtime-01 \\
    --tier markers --tier foundation

Optional:
  --out-dir PATH          (default: hq/ops/health-checks)
  --out PATH.md           (explicit path; skips auto-stamp naming)
  --json-out PATH.json
  --only Q1,Q7,Q9
  --dry-run

Console: live transcript — full question, then per agent host/model, wait, score, full reply.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_SHARED = Path(__file__).resolve().parents[1]
if str(_SHARED) not in sys.path:
    sys.path.insert(0, str(_SHARED))

import interview_agents as ia  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="interview-agents",
        description="Comparative commissioning interview across runtime hosts",
    )
    p.add_argument("--forged", required=True, help="Path to forged-agent.json")
    p.add_argument(
        "--agent",
        action="append",
        dest="agents",
        required=True,
        metavar="RUNTIME[:LABEL]=BINDINGS",
        help="Repeatable. Example: openclaw:agent-host-01=path/to/bindings.json",
    )
    p.add_argument(
        "--script",
        default=None,
        help="Interview script JSON (default: shared/interview_scripts/baseline-comparative-v1.json)",
    )
    p.add_argument(
        "--include-host",
        default=None,
        help="Comma-separated host labels/aliases/IPs to keep (filters --agent list)",
    )
    p.add_argument(
        "--tier",
        action="append",
        dest="tiers",
        default=None,
        help="Repeatable tier filter: markers | foundation | operator (default: all)",
    )
    p.add_argument(
        "--only",
        default=None,
        help="Comma-separated question ids (e.g. Q1,Q7,Q9)",
    )
    p.add_argument(
        "--out-dir",
        default=None,
        help=f"Directory for stamped reports (default: {ia.default_out_dir()})",
    )
    p.add_argument(
        "--out",
        default=None,
        help="Explicit Markdown path (skips auto stamp naming under --out-dir)",
    )
    p.add_argument(
        "--json-out",
        default=None,
        help="Optional JSON receipt path (default: sibling of MD)",
    )
    p.add_argument(
        "--no-inject",
        action="store_true",
        help="Skip OpenBao SSH key inject (debug only)",
    )
    p.add_argument(
        "--dry-run",
        action="store_true",
        help="Resolve agents/questions and print plan; do not chat",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    forged_path = Path(args.forged)
    forged = json.loads(forged_path.read_text(encoding="utf-8"))
    script = ia.load_script(Path(args.script) if args.script else None)

    print("resolving agents / OpenBao inject…", flush=True)
    targets = ia.load_targets(args.agents, inject=not args.no_inject)
    include = (
        [h.strip() for h in args.include_host.split(",")]
        if args.include_host
        else None
    )
    targets = ia.filter_targets(targets, include)

    only = [x.strip() for x in args.only.split(",")] if args.only else None
    questions = ia.select_questions(script, tiers=args.tiers, only=only)
    if not questions:
        print("No questions selected after filters.", file=sys.stderr)
        return 2

    print(f"script: {script.get('scriptId')}", flush=True)
    print(f"agents: {[(t.runtime, t.label, str(t.bindings_path)) for t in targets]}", flush=True)
    print(f"questions: {[q.get('id') for q in questions]}", flush=True)

    if args.dry_run:
        for t in targets:
            print(f"  hostTokens[{t.label}]={sorted(ia.host_tokens(t.bindings, t.label))}", flush=True)
        preview_stamp = "YYYYMMDDTHHMMSSZ"
        md_preview, json_preview = ia.resolve_interview_paths(
            script=script,
            stamp=preview_stamp,
            out=Path(args.out) if args.out else None,
            out_dir=Path(args.out_dir) if args.out_dir else None,
            json_out=Path(args.json_out) if args.json_out else None,
        )
        print(f"would write MD -> {md_preview}", flush=True)
        print(f"would write JSON -> {json_preview}", flush=True)
        return 0

    print("starting remote chats (each probe can take tens of seconds)…", flush=True)
    report = ia.run_interview(
        forged=forged,
        forged_path=forged_path,
        script=script,
        targets=targets,
        questions=questions,
        progress=True,
    )
    stamp = str(report.get("timestamp") or "")
    md_path, json_path = ia.resolve_interview_paths(
        script=script,
        stamp=stamp,
        out=Path(args.out) if args.out else None,
        out_dir=Path(args.out_dir) if args.out_dir else None,
        json_out=Path(args.json_out) if args.json_out else None,
    )
    print("writing report…", flush=True)
    md = ia.render_markdown(report)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(md, encoding="utf-8")
    print(f"Wrote interview MD -> {md_path}", flush=True)

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote interview JSON -> {json_path}", flush=True)

    summary = report.get("summary") or {}
    print(
        f"summary ok={summary.get('ok')} missOrError={summary.get('missOrError')} "
        f"elapsedSec={summary.get('elapsedSec')}",
        flush=True,
    )
    return 0 if summary.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
