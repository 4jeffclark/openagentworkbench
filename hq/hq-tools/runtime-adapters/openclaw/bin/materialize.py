#!/usr/bin/env python3
"""MVP3 OpenClaw materialize - CLI-first, no config-patch inventory.

All input paths must be explicit (no defaults).

The adapter owns runtime install (Appendix E curl) as well as onboard,
workspace files, and config set. export-state / import-state are MVP3.4
stubs (unimplemented; normative continuity is Release Spiral R4).

Commands use verb-object names aligned with adapter primitives.

Examples (from repo root):

  python hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py render-staging \\
    --forged forge/ops/agents-forged/baseline/forged-agent.json \\
    --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/agent-host-02.baseline.json \\
    --staging hq/ops/runtime/openclaw/staging/baseline

  python hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py install-runtime \\
    --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/agent-host-02.baseline.json

  python hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py provision-host \\
    --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/agent-host-02.baseline.json

  python hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py materialize-instance \\
    --forged forge/ops/agents-forged/baseline/forged-agent.json \\
    --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/agent-host-02.baseline.json \\
    --staging hq/ops/runtime/openclaw/staging/baseline

  python hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py validate-runtime \\
    --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/agent-host-02.baseline.json

  python hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py commission-smoke \\
    --forged forge/ops/agents-forged/baseline/forged-agent.json \\
    --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/agent-host-02.baseline.json

  python hq/hq-tools/runtime-adapters/openclaw/bin/materialize.py show-control-ui-url \\
    --bindings hq/hq-tools/runtime-adapters/openclaw/bindings/agent-host-02.baseline.json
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
    apply_full,
    approve_devices,
    control_ui_url,
    install_openclaw,
    print_host_checklist,
    provision_host,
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
    if meta.get("commissionSuiteId"):
        print(f"  commissionSuiteId: {meta['commissionSuiteId']}")
    return 0


def cmd_install(args: argparse.Namespace) -> int:
    bindings = _load_bindings(args.bindings)
    if (bindings.get("target") or {}).get("sshKeySource") == "openbao":
        print("SSH key: injected from OpenBao")
    result = install_openclaw(bindings, force=args.force)
    if result.get("skipped"):
        print(f"Install skipped: {result.get('reason')} ({result.get('path')})")
    else:
        print(f"Installed openclaw -> {result.get('path')}")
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
        skip_onboard=args.skip_onboard,
        skip_connectivity=args.skip_connectivity,
        skip_host_provision=args.skip_host_provision,
        skip_device_approve=args.skip_device_approve,
        force_install=args.force_install,
        force_onboard=args.force_onboard,
        force_host_provision=args.force_host_provision,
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
        elif pid == "workspace":
            print("workspace:")
            for f in phase.get("files") or []:
                print(f"  - {f}")
        elif pid == "provision_host":
            print(f"provision_host: rc={phase.get('returncode', 0)}")
            if phase.get("controlUiUrl"):
                print(f"  Control UI origin: {phase['controlUiUrl']}")
        elif pid == "approve_devices":
            approved = phase.get("approved") or []
            print(f"approve_devices: rc={phase.get('returncode', 0)} count={len(approved)}")
            for entry in approved:
                print(f"  - {entry.get('requestId')} ({entry.get('clientId')})")
        else:
            print(f"{pid}: rc={phase.get('returncode', 0)}")
    return 0


def cmd_provision_host(args: argparse.Namespace) -> int:
    bindings = _load_bindings(args.bindings)
    result = provision_host(bindings, force=args.force)
    if result.get("skipped"):
        print(f"provision-host skipped: {result.get('reason')}")
    else:
        print(f"provision-host ok -> {result.get('controlUiUrl')}")
        if result.get("stdout"):
            print(result["stdout"][-1500:])
    info = control_ui_url(bindings)
    print(f"Control UI: {info['controlUiUrl']}")
    print(info["notes"])
    return 0


def cmd_approve_devices(args: argparse.Namespace) -> int:
    bindings = _load_bindings(args.bindings)
    control_ui_only = not args.all_devices
    result = approve_devices(
        bindings,
        wait_seconds=args.wait,
        latest_only=args.latest,
        control_ui_only=control_ui_only,
    )
    if result.get("skipped"):
        print(f"approve-devices skipped: {result.get('reason')}")
        if args.wait:
            return 1
        return 0
    scope = "control-ui" if result.get("controlUiOnly", True) else "all"
    print(f"approve-devices: approved {len(result.get('approved') or [])} ({scope})")
    for entry in result.get("approved") or []:
        print(
            f"  - {entry.get('requestId')} "
            f"({entry.get('clientId')} / {entry.get('clientMode')} / {entry.get('platform')})"
        )
    return 0


def cmd_approve_control_ui(args: argparse.Namespace) -> int:
    """One-shot: approve latest pending Control UI pairing on --host (no bindings file)."""
    bindings = {
        "target": {
            "host": args.host,
            "sshUser": args.ssh_user,
            "sshKeyPath": args.ssh_key,
        }
    }
    result = approve_devices(
        bindings,
        wait_seconds=0,
        latest_only=True,
        control_ui_only=True,
    )
    if result.get("skipped"):
        print(f"approve-control-ui skipped: {result.get('reason')}")
        return 1
    for entry in result.get("approved") or []:
        print(
            f"approved: {entry.get('requestId')} "
            f"({entry.get('clientId')} / {entry.get('clientMode')} / {entry.get('platform')})"
        )
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    bindings = _load_bindings(args.bindings)
    checks = validate_remote(bindings)
    ok = True
    for name, result in checks.items():
        status = "ok" if result["ok"] else "FAIL"
        print(f"{name}: {status}")
        if not result["ok"]:
            ok = False
            print(result.get("stderr") or result.get("stdout") or "")
    return 0 if ok else 1


def cmd_smoke(args: argparse.Namespace) -> int:
    forged = load_json(Path(args.forged))
    bindings = _load_bindings(args.bindings)
    result = smoke_remote(bindings, forged)
    print(f"smoke ok={result['ok']} found={result['found']} rc={result['returncode']}")
    print(f"expect: {result['expectSubstring']}")
    if result.get("replyText"):
        print("--- replyText ---")
        print(result["replyText"])
    if result.get("stdout") and not result.get("ok"):
        print("--- stdout (tail) ---")
        print(result["stdout"])
    if result.get("stderr"):
        print("--- stderr (tail) ---")
        print(result["stderr"])
    return 0 if result["ok"] else 1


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
    if str(bin_path.parent.parent) not in sys.path:
        sys.path.insert(0, str(bin_path.parent.parent))
    import importlib.util

    spec = importlib.util.spec_from_file_location("oaw_interview_agents_bin", bin_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {bin_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return int(mod.main(argv))


def cmd_host_checklist(args: argparse.Namespace) -> int:
    bindings = _load_bindings(args.bindings, inject=False)
    print(print_host_checklist(bindings))
    return 0


def cmd_control_ui_url(args: argparse.Namespace) -> int:
    bindings = _load_bindings(args.bindings)
    info = control_ui_url(bindings)
    print(info["controlUiUrl"])
    print(info["notes"])
    return 0


STATE_STUB_MESSAGE = (
    "MVP3.4 stub: {primitive} is declared but not implemented. "
    "Same-runtime OpenClaw->OpenClaw backup/restore and host migration "
    "remain Release Spiral R4. See hq/hq-tools/runtime-adapters/openclaw/state-export/ "
    "and state-import/."
)


def cmd_export_state(args: argparse.Namespace) -> int:
    del args  # stub accepts parser args for forward-compatible CLI shape
    print(STATE_STUB_MESSAGE.format(primitive="exportState"), file=sys.stderr)
    return 3


def cmd_import_state(args: argparse.Namespace) -> int:
    del args
    print(STATE_STUB_MESSAGE.format(primitive="importState"), file=sys.stderr)
    return 3


def cmd_all(args: argparse.Namespace) -> int:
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
        "runtime": "openclaw",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "artifactStamp": getattr(args, "artifact_stamp", None),
        "forged": str(args.forged),
        "bindings": str(args.bindings),
        "staging": str(args.staging),
        "smokeOk": True if suite_ok is not None else (rc == 0),
        "suiteOk": suite_ok,
        "configEnactment": "openclaw_cli",
        "configPatchInventory": "not_used",
    }
    out = RECEIPTS_ROOT / f"receipt-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json"
    write_json(out, receipt)
    print(f"Receipt -> {out}")
    return rc


def _add_forged(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "--forged",
        required=True,
        help="Path to forged-agent.json (required)",
    )


def _add_suite(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "--suite",
        required=False,
        help="Path to commission-suite.json (default: sibling of --forged)",
    )


def _add_bindings(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "--bindings",
        required=True,
        help="Path to bindings JSON (required)",
    )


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
        help="Do not install OpenClaw even if missing",
    )
    p.add_argument(
        "--skip-onboard",
        action="store_true",
        help="Do not run onboard even if openclaw.json is missing",
    )
    p.add_argument(
        "--skip-connectivity",
        action="store_true",
        help="Do not enact forged connectivity classes (SSH key/config on agent)",
    )
    p.add_argument(
        "--skip-host-provision",
        action="store_true",
        help="Do not install/configure Caddy TLS terminator",
    )
    p.add_argument(
        "--skip-device-approve",
        action="store_true",
        help="Do not auto-approve pending Control UI device pairings",
    )
    p.add_argument(
        "--force-install",
        action="store_true",
        help="Re-run OpenClaw install even if already on PATH",
    )
    p.add_argument(
        "--force-onboard",
        action="store_true",
        help="Re-run non-interactive onboard even if openclaw.json exists",
    )
    p.add_argument(
        "--force-host-provision",
        action="store_true",
        help="Re-apply Caddy TLS even if already active for this origin",
    )


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="OpenClaw MVP3 materialize (CLI-first). All input paths are required."
    )
    sub = p.add_subparsers(dest="command", required=True)

    r = sub.add_parser(
        "render-staging",
        help="Render workspace files + cli-plan into --staging (local, no SSH)",
    )
    _add_forged(r)
    _add_suite(r)
    _add_bindings(r)
    _add_staging(r)
    r.set_defaults(func=cmd_render)

    i = sub.add_parser(
        "install-runtime",
        help="installRuntime: OpenClaw package via Appendix E install.sh",
    )
    _add_bindings(i)
    i.add_argument(
        "--force",
        action="store_true",
        help="Re-run install even if openclaw is already on PATH",
    )
    i.set_defaults(func=cmd_install)

    ph = sub.add_parser(
        "provision-host",
        help="provisionHostRequirements: Caddy TLS terminator (Appendix E; forge-independent)",
    )
    _add_bindings(ph)
    ph.add_argument(
        "--force",
        action="store_true",
        help="Re-apply Caddyfile/reload even if already active",
    )
    ph.set_defaults(func=cmd_provision_host)

    ad = sub.add_parser(
        "approve-devices",
        help="Approve pending device pairings via bindings (default: Control UI only)",
    )
    _add_bindings(ad)
    ad.add_argument(
        "--wait",
        type=int,
        default=0,
        metavar="SECONDS",
        help="Poll this many seconds for a matching pending request (0=approve now or skip)",
    )
    ad.add_argument(
        "--latest",
        action="store_true",
        help="Approve only the most recent matching pending request",
    )
    ad.add_argument(
        "--all-devices",
        action="store_true",
        help="Approve every pending device (not only Control UI / webchat)",
    )
    ad.set_defaults(func=cmd_approve_devices)

    acu = sub.add_parser(
        "approve-control-ui",
        help="One-shot: approve latest pending Control UI pairing on --host (no bindings file)",
    )
    acu.add_argument(
        "--host",
        required=True,
        help="Agent host IP or DNS name (required)",
    )
    acu.add_argument(
        "--ssh-user",
        default="agent1",
        help="SSH user (default: agent1)",
    )
    acu.add_argument(
        "--ssh-key",
        default=None,
        help="SSH private key path (optional if ssh config already authenticates)",
    )
    acu.set_defaults(func=cmd_approve_control_ui)

    a = sub.add_parser(
        "materialize-instance",
        help=(
            "installRuntime + connectivity + configureRuntime + materializeFiles "
            "+ provision-host + approve-devices"
        ),
    )
    _add_forged(a)
    _add_bindings(a)
    _add_staging(a)
    _add_apply_flags(a)
    a.set_defaults(func=cmd_apply)

    v = sub.add_parser(
        "validate-runtime",
        help="validate: config validate + gateway status + caddy TLS (when enabled)",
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
        help="Print host TLS / device-approve notes",
    )
    _add_bindings(h)
    h.set_defaults(func=cmd_host_checklist)

    u = sub.add_parser(
        "show-control-ui-url",
        help="Print HTTPS Control UI URL with gateway token",
    )
    _add_bindings(u)
    u.set_defaults(func=cmd_control_ui_url)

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
        help="exportState: MVP3.4 stub (unimplemented; same-runtime continuity = R4)",
    )
    es.add_argument(
        "--forged",
        required=False,
        help="Reserved: forged-agent.json (not used by stub)",
    )
    es.add_argument(
        "--bindings",
        required=False,
        help="Reserved: bindings JSON (not used by stub)",
    )
    es.add_argument(
        "--out",
        required=False,
        help="Reserved: export package path (not used by stub)",
    )
    es.set_defaults(func=cmd_export_state)

    ims = sub.add_parser(
        "import-state",
        help="importState: MVP3.4 stub (unimplemented; same-runtime continuity = R4)",
    )
    ims.add_argument(
        "--forged",
        required=False,
        help="Reserved: forged-agent.json (not used by stub)",
    )
    ims.add_argument(
        "--bindings",
        required=False,
        help="Reserved: bindings JSON (not used by stub)",
    )
    ims.add_argument(
        "--package",
        required=False,
        help="Reserved: import package path (not used by stub)",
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


if __name__ == "__main__":
    raise SystemExit(main())
