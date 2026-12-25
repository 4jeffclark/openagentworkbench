#!/usr/bin/env python3
"""MVP4 Hermes materialize - CLI-first, no hermes claw migrate.

All input paths must be explicit (no defaults).

Commands use verb-object names aligned with adapter primitives.
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

_LIB = Path(__file__).resolve().parents[1] / "lib"
if str(_LIB.parent) not in sys.path:
    sys.path.insert(0, str(_LIB.parent))

from lib.common import RECEIPTS_ROOT, load_json, write_json  # noqa: E402
from lib.openbao import OpenBaoError, inject_openbao_secrets  # noqa: E402
from lib.render import render  # noqa: E402
from lib.remote import (  # noqa: E402
    RemoteError,
    apply_full,
    install_hermes,
    operator_surface_notes,
    print_host_checklist,
    smoke_remote,
    suite_remote,
    validate_remote,
)

_SHARED = Path(__file__).resolve().parents[2] / "shared"
if str(_SHARED) not in sys.path:
    sys.path.insert(0, str(_SHARED))
import artifact_stamp as _stamps  # noqa: E402
import commission_suite as _cs  # noqa: E402


def _load_suite(forged_path: Path, suite_arg: str | None) -> dict:
    path = Path(suite_arg) if suite_arg else _cs.default_suite_path(forged_path)
    return _cs.load_suite(path)


def _resolve_staging(args: argparse.Namespace) -> tuple[Path, str]:
    """Return (stamped staging dir, stamp). Mutates args.staging to resolved path."""
    stamp = getattr(args, "artifact_stamp", None) or _stamps.utc_stamp()
    resolved = _stamps.resolve_staging_dir(args.staging, stamp=stamp)
    args.staging = str(resolved)
    args.artifact_stamp = stamp
    return resolved, stamp


def _load_bindings(path: str | Path, *, inject: bool = True) -> dict:
    bindings = load_json(Path(path))
    if not inject:
        return bindings
    return inject_openbao_secrets(bindings)


def cmd_render(args: argparse.Namespace) -> int:
    forged_path = Path(args.forged)
    forged = load_json(forged_path)
    bindings = _load_bindings(args.bindings, inject=False)
    suite = _load_suite(forged_path, getattr(args, "suite", None))
    staging, stamp = _resolve_staging(args)
    meta = render(forged, bindings, staging, suite=suite, stamp=stamp)
    print(f"Rendered staging -> {staging}")
    print(f"  artifactStamp: {stamp}")
    for rel in meta["files"]:
        print(f"  - {rel}")
    print(f"  HERMES_HOME hint: {meta.get('hermesHomeHint')}")
    print(f"  commissionSuiteId: {meta.get('commissionSuiteId')}")
    print(f"  operator_cli: {meta['capabilityNotes'].get('operator_cli')}")
    print(f"  operator_web_ui: {meta['capabilityNotes'].get('operator_web_ui')}")
    return 0


def cmd_install(args: argparse.Namespace) -> int:
    bindings = _load_bindings(args.bindings)
    if (bindings.get("target") or {}).get("sshKeySource") == "openbao":
        print("SSH key: injected from OpenBao")
    result = install_hermes(bindings, force=args.force)
    if result.get("skipped"):
        print(f"Install skipped: {result.get('reason')} ({result.get('path')})")
    else:
        print(f"Installed hermes -> {result.get('path')}")
        if result.get("stdout"):
            print(result["stdout"][-1500:])
    return 0


def cmd_apply(args: argparse.Namespace) -> int:
    bindings = _load_bindings(args.bindings)
    if (bindings.get("target") or {}).get("sshKeySource") == "openbao":
        print("SSH key: injected from OpenBao")
    forged = None
    if getattr(args, "forged", None):
        forged = load_json(Path(args.forged))
    staging = Path(args.staging)
    if not _stamps.has_trailing_stamp(staging.name):
        # Allow applying an already-stamped dir; if label-only, require stamp or prior render path.
        print(
            "Staging path has no UTC stamp suffix. Pass the stamped directory from render-staging "
            f"(e.g. {staging.name}-YYYYMMDDTHHMMSSZ).",
            file=sys.stderr,
        )
        return 2
    if not (staging / "cli-plan.json").is_file():
        print("No staging cli-plan.json - run render-staging first", file=sys.stderr)
        return 2
    summary = apply_full(
        bindings,
        staging,
        forged=forged,
        skip_install=args.skip_install,
        skip_connectivity=args.skip_connectivity,
        force_install=args.force_install,
    )
    for phase in summary["phases"]:
        pid = phase.get("id", "?")
        if phase.get("skipped"):
            print(f"{pid}: skipped ({phase.get('reason')})")
        elif pid == "connectivity":
            classes = phase.get("classes") or []
            print(f"connectivity: classes={classes}")
            for entry in phase.get("results") or []:
                print(f"  - {entry.get('class')}: {entry.get('status')}")
        elif pid == "configure_and_materialize":
            print("configure_and_materialize:")
            for step in phase.get("steps") or []:
                if step.get("skipped"):
                    print(f"  - {step.get('id')}: skipped ({step.get('reason')})")
                elif step.get("secretInjected"):
                    print(f"  - {step.get('id')}: secret injected (value redacted)")
                elif step.get("file"):
                    print(f"  - {step.get('id')}: {step.get('file')}")
                else:
                    print(f"  - {step.get('id')}: rc={step.get('returncode', 0)}")
        else:
            print(f"{pid}: rc={phase.get('returncode', 0)}")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    bindings = _load_bindings(args.bindings)
    result = validate_remote(bindings)
    print(result.get("stdout") or "")
    if result.get("stderr"):
        print(result["stderr"], file=sys.stderr)
    return 0 if result.get("ok") else 1


def cmd_smoke(args: argparse.Namespace) -> int:
    bindings = _load_bindings(args.bindings)
    forged = load_json(Path(args.forged))
    result = smoke_remote(bindings, forged)
    print(result.get("stdout") or "")
    if result.get("matched"):
        print(f"Smoke OK: matched expectSubstring={result.get('expectSubstring')!r}")
        return 0
    print(
        f"Smoke FAIL: expectSubstring={result.get('expectSubstring')!r} not found",
        file=sys.stderr,
    )
    return 1


def _print_suite(result: dict) -> None:
    summary = result.get("summary") or {}
    print(
        f"suite ok={result.get('ok')} id={result.get('suiteId')} "
        f"hardFails={summary.get('hardFails')} softFails={summary.get('softFails')} "
        f"skipped={summary.get('skipped')}"
    )
    for row in result.get("results") or []:
        if row.get("skipped"):
            print(f"  SKIP {row.get('id')}: {row.get('skipReason')}")
            continue
        status = "PASS" if row.get("ok") else "FAIL"
        print(f"  {status} {row.get('id')} ({row.get('level')}/{row.get('severity')})")
        if not row.get("ok"):
            if row.get("missingExpectAll"):
                print(f"    missingExpectAll: {row.get('missingExpectAll')}")
            if row.get("forbiddenHits"):
                print(f"    forbiddenHits: {row.get('forbiddenHits')}")
            if row.get("expectAnyOk") is False:
                print("    expectAnyOk: False")
            print(f"    reply: {(row.get('replyText') or '')[:300]}")


def cmd_suite(args: argparse.Namespace) -> int:
    forged_path = Path(args.forged)
    forged = load_json(forged_path)
    suite = _load_suite(forged_path, getattr(args, "suite", None))
    bindings = _load_bindings(args.bindings)
    result = suite_remote(bindings, forged, suite)
    _print_suite(result)
    out = getattr(args, "out", None)
    if out:
        write_json(Path(out), result)
        print(f"Wrote suite receipt -> {out}")
    elif result.get("ok"):
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        path = RECEIPTS_ROOT / f"suite-{stamp}.json"
        write_json(path, result)
        print(f"Wrote suite receipt -> {path}")
    return 0 if result.get("ok") else 1


def cmd_interview_agents(args: argparse.Namespace) -> int:
    """Delegate to shared comparative interview CLI."""
    bin_path = Path(__file__).resolve().parents[2] / "shared" / "bin" / "interview-agents.py"
    argv = [
        "--forged",
        args.forged,
    ]
    for agent in args.agents:
        argv.extend(["--agent", agent])
    if getattr(args, "script", None):
        argv.extend(["--script", args.script])
    if getattr(args, "include_host", None):
        argv.extend(["--include-host", args.include_host])
    for tier in getattr(args, "tiers", None) or []:
        argv.extend(["--tier", tier])
    if getattr(args, "only", None):
        argv.extend(["--only", args.only])
    if getattr(args, "out", None):
        argv.extend(["--out", args.out])
    if getattr(args, "out_dir", None):
        argv.extend(["--out-dir", args.out_dir])
    if getattr(args, "json_out", None):
        argv.extend(["--json-out", args.json_out])
    if getattr(args, "no_inject", False):
        argv.append("--no-inject")
    if getattr(args, "dry_run", False):
        argv.append("--dry-run")
    # Import shared main without spawning a subprocess (keeps OpenBao env).
    if str(bin_path.parent.parent) not in sys.path:
        sys.path.insert(0, str(bin_path.parent.parent))
    import interview_agents as _ia  # noqa: F401
    import importlib.util

    spec = importlib.util.spec_from_file_location("oaw_interview_agents_bin", bin_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {bin_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return int(mod.main(argv))


def cmd_host_checklist(args: argparse.Namespace) -> int:
    bindings = _load_bindings(args.bindings, inject=False)
    print_host_checklist(bindings)
    return 0


def cmd_operator_surface(args: argparse.Namespace) -> int:
    bindings = _load_bindings(args.bindings, inject=False)
    info = operator_surface_notes(bindings)
    print(f"surface: {info['surface']}")
    print(f"profile: {info['profile']}")
    print(f"hermesHome: {info['hermesHome']}")
    print(info["notes"])
    return 0


STATE_STUB_MESSAGE = (
    "MVP4.6 stub: {primitive} is declared but not implemented. "
    "Same-runtime Hermes->Hermes backup/restore and host migration "
    "remain Release Spiral R4. See hq/hq-tools/runtime-adapters/hermes/state-export/ "
    "and state-import/."
)


def cmd_export_state(args: argparse.Namespace) -> int:
    del args
    print(STATE_STUB_MESSAGE.format(primitive="exportState"), file=sys.stderr)
    return 3


def cmd_import_state(args: argparse.Namespace) -> int:
    del args
    print(STATE_STUB_MESSAGE.format(primitive="importState"), file=sys.stderr)
    return 3


def cmd_all(args: argparse.Namespace) -> int:
    # One stamp for the whole materialize-all pipeline.
    args.artifact_stamp = getattr(args, "artifact_stamp", None) or _stamps.utc_stamp()
    rc = cmd_render(args)
    if rc != 0:
        return rc
    rc = cmd_apply(args)
    if rc != 0:
        return rc
    rc = cmd_validate(args)
    if rc != 0:
        return rc
    rc = cmd_smoke(args)
    suite_ok = None
    if rc == 0:
        suite_rc = cmd_suite(args)
        suite_ok = suite_rc == 0
        if suite_rc != 0:
            rc = suite_rc
    receipt = {
        "schemaVersion": "0.1.1",
        "spiral": "MVP4.7",
        "runtime": "hermes",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "artifactStamp": getattr(args, "artifact_stamp", None),
        "forged": str(args.forged),
        "bindings": str(args.bindings),
        "staging": str(args.staging),
        "smokeOk": True if suite_ok is not None else (rc == 0),
        "suiteOk": suite_ok,
        "configEnactment": "hermes_cli",
        "clawMigrate": "forbidden",
    }
    out = RECEIPTS_ROOT / f"receipt-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json"
    write_json(out, receipt)
    print(f"Receipt -> {out}")
    return rc


def _add_forged(p: argparse.ArgumentParser) -> None:
    p.add_argument("--forged", required=True, help="Path to forged-agent.json (required)")


def _add_suite(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "--suite",
        required=False,
        help="Path to commission-suite.json (default: sibling of --forged)",
    )


def _add_bindings(p: argparse.ArgumentParser) -> None:
    p.add_argument("--bindings", required=True, help="Path to bindings JSON (required)")


def _add_staging(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "--staging",
        required=True,
        help=(
            "Staging directory label or path (required). "
            "render-staging / materialize-all append -YYYYMMDDTHHMMSSZ unless already stamped."
        ),
    )
    p.add_argument(
        "--artifact-stamp",
        required=False,
        dest="artifact_stamp",
        help="Optional UTC stamp YYYYMMDDTHHMMSSZ (default: now). Shared across materialize-all.",
    )


def _add_apply_flags(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "--skip-install",
        action="store_true",
        help="Do not install Hermes even if missing",
    )
    p.add_argument(
        "--skip-connectivity",
        action="store_true",
        help="Do not enact forged connectivity classes",
    )
    p.add_argument(
        "--force-install",
        action="store_true",
        help="Re-run Hermes install even if already on PATH",
    )


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Hermes MVP4 materialize (CLI-first). All input paths are required."
    )
    sub = p.add_subparsers(dest="command", required=True)

    r = sub.add_parser(
        "render-staging",
        help="Render SOUL.md + AGENTS.md + cli-plan into --staging (local, no SSH)",
    )
    _add_forged(r)
    _add_suite(r)
    _add_bindings(r)
    _add_staging(r)
    r.set_defaults(func=cmd_render)

    i = sub.add_parser(
        "install-runtime",
        help="installRuntime: Hermes via official install.sh",
    )
    _add_bindings(i)
    i.add_argument(
        "--force",
        action="store_true",
        help="Re-run install even if hermes is already on PATH",
    )
    i.set_defaults(func=cmd_install)

    a = sub.add_parser(
        "materialize-instance",
        help="installRuntime + connectivity + configureRuntime + materializeFiles",
    )
    _add_forged(a)
    _add_bindings(a)
    _add_staging(a)
    _add_apply_flags(a)
    a.set_defaults(func=cmd_apply)

    v = sub.add_parser(
        "validate-runtime",
        help="validate: hermes doctor on bindings profile",
    )
    _add_bindings(v)
    v.set_defaults(func=cmd_validate)

    s = sub.add_parser(
        "commission-smoke",
        help="commissionDialogue: conversational smoke for forged smokeMarker",
    )
    _add_forged(s)
    _add_bindings(s)
    s.set_defaults(func=cmd_smoke)

    su = sub.add_parser(
        "commission-suite",
        help="MVP4.7 cross-runtime commissioning suite (L0–L3; optional L4)",
    )
    _add_forged(su)
    _add_suite(su)
    _add_bindings(su)
    su.add_argument(
        "--out",
        required=False,
        help="Optional path for suite receipt JSON",
    )
    su.set_defaults(func=cmd_suite)

    iv = sub.add_parser(
        "interview-agents",
        help="Comparative commissioning interview (shared CLI; multi-runtime MD report)",
    )
    iv.add_argument("--forged", required=True, help="Path to forged-agent.json")
    iv.add_argument(
        "--agent",
        action="append",
        dest="agents",
        required=True,
        metavar="RUNTIME[:LABEL]=BINDINGS",
        help="Repeatable agent target (see shared/bin/interview-agents.py)",
    )
    iv.add_argument("--script", default=None)
    iv.add_argument("--include-host", default=None)
    iv.add_argument("--tier", action="append", dest="tiers", default=None)
    iv.add_argument("--only", default=None)
    iv.add_argument("--out-dir", default=None, help="Default: hq/ops/health-checks (stamped)")
    iv.add_argument("--out", default=None, help="Explicit MD path (skips auto-stamp naming)")
    iv.add_argument("--json-out", default=None)
    iv.add_argument("--no-inject", action="store_true")
    iv.add_argument("--dry-run", action="store_true")
    iv.set_defaults(func=cmd_interview_agents)

    h = sub.add_parser(
        "show-host-checklist",
        help="Print Hermes host / profile / operator-surface notes",
    )
    _add_bindings(h)
    h.set_defaults(func=cmd_host_checklist)

    u = sub.add_parser(
        "show-operator-surface",
        help="Print degraded operator surface (CLI/doctor; no Control UI)",
    )
    _add_bindings(u)
    u.set_defaults(func=cmd_operator_surface)

    al = sub.add_parser(
        "materialize-all",
        help="render-staging -> materialize-instance -> validate-runtime -> commission-smoke -> commission-suite -> receipt",
    )
    _add_forged(al)
    _add_suite(al)
    _add_bindings(al)
    _add_staging(al)
    _add_apply_flags(al)
    al.set_defaults(func=cmd_all)

    es = sub.add_parser(
        "export-state",
        help="exportState: MVP4.6 stub (unimplemented; same-runtime continuity = R4)",
    )
    es.set_defaults(func=cmd_export_state)

    ims = sub.add_parser(
        "import-state",
        help="importState: MVP4.6 stub (unimplemented; same-runtime continuity = R4)",
    )
    ims.set_defaults(func=cmd_import_state)

    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        return int(args.func(args))
    except OpenBaoError as exc:
        print(f"OpenBao inject failed: {exc}", file=sys.stderr)
        return 2
    except RemoteError as exc:
        print(f"Remote failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
