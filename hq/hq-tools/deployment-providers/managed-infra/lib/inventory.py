#!/usr/bin/env python3
"""Compute inventory consult + status maintenance (MVP).

Humans add/retire LXC rows in the inventory CSV (and create containers out of band).
HQ automation resolves hosts and updates status / agent-slot occupancy only.
"""
from __future__ import annotations

import csv
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

HOST_COL = "hostname (DNS Not Available, Use IP)"
AGENT_SLOTS = [f"agent_{i}" for i in range(1, 9)]


@dataclass
class HostRecord:
    hostname: str
    ip_address: str
    mode: str  # assume
    status: str | None = None
    utilization: str | None = None
    node: str | None = None
    notes: str | None = None
    source: str | None = None
    agent_slots: dict[str, str] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in asdict(self).items() if v is not None}


def load_inventory(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def save_inventory(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        raise ValueError("refusing to write empty inventory")
    fieldnames = list(rows[0].keys())
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _host_name(row: dict[str, str]) -> str:
    return (row.get(HOST_COL) or row.get("hostname") or "").strip()


def find_row(
    rows: list[dict[str, str]],
    *,
    hostname: str | None = None,
    ip_address: str | None = None,
) -> dict[str, str]:
    for row in rows:
        host = _host_name(row)
        ip = (row.get("ip_address") or "").strip()
        if hostname and host == hostname:
            return row
        if ip_address and ip == ip_address:
            return row
    raise LookupError(
        f"host not found in inventory (hostname={hostname!r} ip={ip_address!r})"
    )


def row_to_record(row: dict[str, str], *, source: str) -> HostRecord:
    slots = {k: (row.get(k) or "").strip() for k in AGENT_SLOTS if k in row}
    return HostRecord(
        hostname=_host_name(row),
        ip_address=(row.get("ip_address") or "").strip(),
        mode="assume",
        status=(row.get("status") or None),
        utilization=(row.get("utilization") or None),
        node=(row.get("region") or None),
        notes=(row.get("notes") or None),
        source=source,
        agent_slots=slots or None,
    )


def assume_from_inventory(
    *,
    inventory_path: Path,
    hostname: str | None = None,
    ip_address: str | None = None,
) -> HostRecord:
    rows = load_inventory(inventory_path)
    row = find_row(rows, hostname=hostname, ip_address=ip_address)
    return row_to_record(row, source=str(inventory_path))


def assume_from_bindings(bindings: dict[str, Any]) -> HostRecord:
    target = bindings.get("target") or {}
    host = target.get("host")
    if not host:
        raise ValueError("bindings.target.host is required for assume mode")
    return HostRecord(
        hostname=str(bindings.get("instanceId") or host),
        ip_address=str(host),
        mode="assume",
        notes="Resolved from bindings.target.host (preprovisioned OAW host template host)",
        source="bindings",
    )


def set_host_status(
    *,
    inventory_path: Path,
    hostname: str | None = None,
    ip_address: str | None = None,
    status: str,
) -> HostRecord:
    """Update status column only. Does not add or remove inventory rows."""
    rows = load_inventory(inventory_path)
    row = find_row(rows, hostname=hostname, ip_address=ip_address)
    row["status"] = status
    save_inventory(inventory_path, rows)
    return row_to_record(row, source=str(inventory_path))


def set_agent_slot(
    *,
    inventory_path: Path,
    hostname: str | None = None,
    ip_address: str | None = None,
    slot: int,
    value: str,
) -> HostRecord:
    """Update agent_N occupancy. Does not add or remove inventory rows."""
    if slot < 1 or slot > 8:
        raise ValueError("slot must be 1..8")
    key = f"agent_{slot}"
    rows = load_inventory(inventory_path)
    row = find_row(rows, hostname=hostname, ip_address=ip_address)
    if key not in row:
        raise KeyError(f"inventory row missing column {key}")
    row[key] = value
    # refresh utilization as occupied/total simple count
    occupied = sum(
        1
        for s in AGENT_SLOTS
        if (row.get(s) or "").strip() not in {"", "VACANT", "RESERVED"}
    )
    total = sum(1 for s in AGENT_SLOTS if (row.get(s) or "").strip() != "RESERVED")
    if total:
        row["utilization"] = f"{occupied}/{total}"
    save_inventory(inventory_path, rows)
    return row_to_record(row, source=str(inventory_path))


def list_hosts(inventory_path: Path) -> list[dict[str, Any]]:
    rows = load_inventory(inventory_path)
    return [row_to_record(r, source=str(inventory_path)).to_dict() for r in rows]
