#!/usr/bin/env python3
"""managed-infra host resolve + inventory status CLI.

Humans create LXC containers and add/retire inventory rows.
This CLI assumes preprovisioned hosts and updates status/slots only.

Examples:

  python hq/hq-tools/deployment-providers/managed-infra/bin/inventory-host.py assume \\
    --hostname agent-host-01

  python hq/hq-tools/deployment-providers/managed-infra/bin/inventory-host.py set-status \\
    --hostname agent-host-01 --status IN_USE

  python hq/hq-tools/deployment-providers/managed-infra/bin/inventory-host.py set-slot \\
    --hostname agent-host-01 --slot 1 --value baseline
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_LIB = Path(__file__).resolve().parents[1] / "lib"
if str(_LIB) not in sys.path:
    sys.path.insert(0, str(_LIB))

import inventory as inv  # noqa: E402

_HQ_TOOLS = Path(__file__).resolve().parents[3]
if str(_HQ_TOOLS) not in sys.path:
    sys.path.insert(0, str(_HQ_TOOLS))
from lib.paths import compute_inventory_path  # noqa: E402


def _emit(record: dict, out: str | None) -> int:
    text = json.dumps(record, indent=2) + "\n"
    if out:
        Path(out).write_text(text, encoding="utf-8")
    sys.stdout.write(text)
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    hosts = inv.list_hosts(Path(args.inventory))
    return _emit({"hosts": hosts, "count": len(hosts)}, args.out)


def cmd_assume(args: argparse.Namespace) -> int:
    if args.bindings:
        bindings = json.loads(Path(args.bindings).read_text(encoding="utf-8"))
        record = inv.assume_from_bindings(bindings)
    else:
        record = inv.assume_from_inventory(
            inventory_path=Path(args.inventory),
            hostname=args.hostname,
            ip_address=args.ip,
        )
    return _emit(record.to_dict(), args.out)


def cmd_set_status(args: argparse.Namespace) -> int:
    record = inv.set_host_status(
        inventory_path=Path(args.inventory),
        hostname=args.hostname,
        ip_address=args.ip,
        status=args.status,
    )
    return _emit(record.to_dict(), args.out)


def cmd_set_slot(args: argparse.Namespace) -> int:
    record = inv.set_agent_slot(
        inventory_path=Path(args.inventory),
        hostname=args.hostname,
        ip_address=args.ip,
        slot=args.slot,
        value=args.value,
    )
    return _emit(record.to_dict(), args.out)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description="MVP compute inventory assume + status (no hypervisor automation)"
    )
    p.add_argument("--inventory", default=None)
    sub = p.add_subparsers(dest="cmd", required=True)

    ls = sub.add_parser("list", help="List inventory hosts")
    ls.add_argument("--out")
    ls.set_defaults(func=cmd_list)

    a = sub.add_parser("assume", help="Resolve a preprovisioned host")
    a.add_argument("--hostname")
    a.add_argument("--ip")
    a.add_argument("--bindings")
    a.add_argument("--out")
    a.set_defaults(func=cmd_assume)

    st = sub.add_parser("set-status", help="Update host status column")
    st.add_argument("--hostname")
    st.add_argument("--ip")
    st.add_argument("--status", required=True)
    st.add_argument("--out")
    st.set_defaults(func=cmd_set_status)

    sl = sub.add_parser("set-slot", help="Update agent_N occupancy (not add/retire host)")
    sl.add_argument("--hostname")
    sl.add_argument("--ip")
    sl.add_argument("--slot", type=int, required=True)
    sl.add_argument("--value", required=True, help="e.g. baseline or VACANT")
    sl.add_argument("--out")
    sl.set_defaults(func=cmd_set_slot)

    args = p.parse_args(argv)
    if not args.inventory:
        args.inventory = str(compute_inventory_path())
    try:
        return args.func(args)
    except Exception as exc:  # noqa: BLE001
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
