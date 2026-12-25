#!/usr/bin/env python3
"""Track B self-check: inventory assume + status, deploy dry-run lineage.

Requires an instance tree (OAW_INSTANCE_ROOT). Skips when none is present so
OS-only CI can still pass.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

_HQ_TOOLS = Path(__file__).resolve().parents[3]
if str(_HQ_TOOLS) not in sys.path:
    sys.path.insert(0, str(_HQ_TOOLS))
from lib.paths import hq_tools_root, maybe_instance_root, os_root  # noqa: E402

OS = os_root()
TOOLS = hq_tools_root()
INST = maybe_instance_root()


def run(cmd: list[str]) -> dict:
    env = os.environ.copy()
    env["OAW_OS_ROOT"] = str(OS)
    if INST is not None:
        env["OAW_INSTANCE_ROOT"] = str(INST)
    proc = subprocess.run(
        cmd,
        cwd=str(INST or OS),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        print("FAIL:", " ".join(cmd))
        print(proc.stdout)
        print(proc.stderr)
        raise SystemExit(proc.returncode)
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        start = proc.stdout.find("{")
        end = proc.stdout.rfind("}")
        return json.loads(proc.stdout[start : end + 1])


def main() -> int:
    if INST is None:
        print("SKIP: Track B requires an instance root (OAW_INSTANCE_ROOT)")
        return 0

    py = sys.executable
    inventory = INST / "hq/ops/compute/compute-inventory.csv"
    assume = run(
        [
            py,
            str(TOOLS / "deployment-providers/managed-infra/bin/inventory-host.py"),
            "--inventory",
            str(inventory),
            "assume",
            "--hostname",
            "agent-host-01",
        ]
    )
    assert assume["mode"] == "assume"
    assert assume.get("hostname") == "agent-host-01"
    assert assume.get("ip_address")
    print("PASS: assume agent-host-01 from inventory")

    listed = run(
        [
            py,
            str(TOOLS / "deployment-providers/managed-infra/bin/inventory-host.py"),
            "--inventory",
            str(inventory),
            "list",
        ]
    )
    assert listed["count"] >= 1
    print("PASS: inventory list")

    oc_bindings = INST / (
        "hq/hq-tools/runtime-adapters/openclaw/bindings/"
        "hq-host.local.agent-host-01.baseline.example.json"
    )
    hermes_bindings = INST / (
        "hq/hq-tools/runtime-adapters/hermes/bindings/"
        "hq-host.local.runtime-01.baseline.example.json"
    )

    lineage = run(
        [
            py,
            str(TOOLS / "control-plane/deploy/bin/deploy-managed-field.py"),
            "--request",
            str(TOOLS / "control-plane/placement/examples/deployment-request.baseline-field-openclaw.json"),
            "--bindings",
            str(oc_bindings),
            "--inventory",
            str(inventory),
            "--hostname",
            "agent-host-01",
            "--dry-run",
            "--artifact-stamp",
            "20260731T000000Z",
        ]
    )
    assert lineage["selectedPlacementRowId"] == "oaw-managed-full-field"
    assert lineage["runtime"] == "openclaw"
    assert lineage["provider"] == "managed-infra"
    assert lineage["mediation"]["outcome"] in {
        "compatible",
        "compatible-with-approved-degradation",
    }
    assert lineage["inference"]["litellmModelId"] == "oaw/commission"
    assert lineage["dryRun"] is True
    assert lineage["host"]["mode"] == "assume"
    assert lineage["resolvedAxes"]["infrastructureTenancy"] == "operator-tenant"
    assert lineage["resolvedAxes"]["hqOperability"] == "managed"
    assert lineage["resolvedAxes"]["capabilityFidelity"] == "full"
    assert lineage["resolvedAxes"]["uxPresence"] == "field"
    print("PASS: openclaw managed-field deploy dry-run lineage")

    lineage_h = run(
        [
            py,
            str(TOOLS / "control-plane/deploy/bin/deploy-managed-field.py"),
            "--request",
            str(TOOLS / "control-plane/placement/examples/deployment-request.baseline-field-hermes.json"),
            "--bindings",
            str(hermes_bindings),
            "--inventory",
            str(inventory),
            "--hostname",
            "runtime-01",
            "--dry-run",
            "--artifact-stamp",
            "20260731T000001Z",
        ]
    )
    assert lineage_h["runtime"] == "hermes"
    assert lineage_h["mediation"]["outcome"] == "compatible"
    print("PASS: hermes managed-field deploy dry-run lineage")

    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "deploy_managed_field",
        TOOLS / "control-plane/deploy/bin/deploy-managed-field.py",
    )
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    merged = mod.merge_inference_into_bindings(
        {"inference": {"modelId": "old"}},
        {"inference": {"litellmModelId": "new-model", "fallbackModelIds": ["fb"]}},
    )
    assert merged["inference"]["modelId"] == "new-model"
    assert merged["inference"]["models"] == ["fb"]
    assert merged["inference"]["selectedBy"] == "deployment_request"
    print("PASS: inference merge from deployment request (MVP5.8/5.9)")

    print("all Track B self-checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
