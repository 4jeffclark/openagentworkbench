#!/usr/bin/env python3
"""Track C self-check: mediate, issue kit, publish lock, claim into temp vanilla project.

Requires an instance tree (OAW_INSTANCE_ROOT). Skips when none is present.
"""
from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

_HQ_TOOLS = Path(__file__).resolve().parents[3]
if str(_HQ_TOOLS) not in sys.path:
    sys.path.insert(0, str(_HQ_TOOLS))
from lib.paths import hq_tools_root, maybe_instance_root, os_root, runtime_ops_root  # noqa: E402

OS = os_root()
TOOLS = hq_tools_root()
INST = maybe_instance_root()


def run(cmd: list[str], *, cwd: Path | None = None) -> dict:
    env = os.environ.copy()
    env["OAW_OS_ROOT"] = str(OS)
    if INST is not None:
        env["OAW_INSTANCE_ROOT"] = str(INST)
    proc = subprocess.run(
        cmd,
        cwd=str(cwd or INST or OS),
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


def _rmtree(path: Path) -> None:
    if not path.exists():
        return

    def _onexc(func, p, exc):  # noqa: ANN001
        try:
            os.chmod(p, stat.S_IWRITE)
            func(p)
        except Exception:
            pass

    shutil.rmtree(path, onexc=_onexc)


def main() -> int:
    if INST is None:
        print("SKIP: Track C requires an instance root (OAW_INSTANCE_ROOT)")
        return 0

    py = sys.executable
    stamp = "20260731T120000Z"
    request = TOOLS / "control-plane/placement/examples/deployment-request.hqops-cursor.json"
    bindings = INST / "hq/hq-tools/runtime-adapters/cursor/bindings/hqops.claim.example.json"
    kit_dir = runtime_ops_root("cursor") / f"kits/hqops-selfcheck-{stamp}"
    _rmtree(kit_dir)

    # Dry-run issue lineage
    lineage_dry = run(
        [
            py,
            str(TOOLS / "control-plane/deploy/bin/issue-cursor-seat.py"),
            "--request",
            str(request),
            "--bindings",
            str(bindings),
            "--dry-run",
            "--artifact-stamp",
            stamp,
        ]
    )
    assert lineage_dry["kind"] == "issued_seat_kit_lineage"
    assert lineage_dry["runtime"] == "cursor"
    assert lineage_dry["provider"] == "git-kit-issued"
    assert lineage_dry["mediation"]["outcome"] == "compatible-with-approved-degradation"
    assert lineage_dry["resolvedAxes"]["hqOperability"] == "issued"
    assert lineage_dry["dryRun"] is True
    print("PASS: issue dry-run lineage (mediation degraded seat)")

    # Live issue + local git commit lock
    lineage = run(
        [
            py,
            str(TOOLS / "control-plane/deploy/bin/issue-cursor-seat.py"),
            "--request",
            str(request),
            "--bindings",
            str(bindings),
            "--kit-out",
            str(kit_dir),
            "--local-git-commit",
            "--artifact-stamp",
            stamp,
            "--instance-id",
            f"hqops-selfcheck-{stamp.lower()}",
        ]
    )
    assert lineage["dryRun"] is False
    assert lineage["kit"]["contentHash"] and lineage["kit"]["contentHash"].startswith(
        "sha256:"
    )
    assert lineage["kit"]["resolvedCommit"]
    assert (kit_dir / "lock.json").is_file()
    print("PASS: issue + publish contentHash + local resolvedCommit")

    # GitHub publish dry-run plan (no token, no network push)
    plan_lineage = run(
        [
            py,
            str(TOOLS / "control-plane/deploy/bin/issue-cursor-seat.py"),
            "--request",
            str(request),
            "--bindings",
            str(bindings),
            "--kit-out",
            str(kit_dir.parent / f"hqops-ghplan-{stamp}"),
            "--repo-url",
            "https://github.com/example-org/oaw-hqops-kit",
            "--publish-github",
            "--artifact-stamp",
            f"{stamp[:-1]}1Z",
            "--instance-id",
            f"hqops-ghplan-{stamp.lower()}",
        ]
    )
    gh = (plan_lineage.get("kit") or {}).get("githubPublish") or {}
    assert gh.get("dryRun") is True
    assert gh.get("mode") == "github_push"
    assert "OAW_GITHUB_TOKEN" in str(gh.get("tokenEnvCandidates"))
    print("PASS: GitHub publish dry-run plan (injected-token path)")

    val = run(
        [
            py,
            str(TOOLS / "runtime-adapters/cursor/bin/validate-kit.py"),
            "--kit",
            str(kit_dir),
        ]
    )
    assert val["ok"] is True
    print("PASS: validate-kit")

    # Claim into temp vanilla project
    with tempfile.TemporaryDirectory(prefix="oaw-vanilla-") as tmp:
        target = Path(tmp) / "vanilla-cursor-project"
        target.mkdir()
        (target / "README.md").write_text("# vanilla\n", encoding="utf-8")
        receipt = run(
            [
                py,
                str(TOOLS / "runtime-adapters/cursor/bin/claim-kit.py"),
                "--kit",
                str(kit_dir),
                "--target",
                str(target),
            ]
        )
        assert receipt["kind"] == "issued_seat_claim_receipt"
        assert (target / "AGENTS.md").is_file()
        assert (target / "IDENTITY.md").is_file()
        assert (target / ".cursor" / "rules" / "oaw-hqops.mdc").is_file()
        assert (target / ".oaw" / "claim-receipt.json").is_file()
        assert (target / "secret-refs.json").is_file()
        # Ensure no secret values leaked as obvious keys
        refs = json.loads((target / "secret-refs.json").read_text(encoding="utf-8"))
        blob = json.dumps(refs).lower()
        assert "sk-" not in blob
        print("PASS: claim into vanilla project")

        # Refuse monorepo overlay
        proc = subprocess.run(
            [
                py,
                str(TOOLS / "runtime-adapters/cursor/bin/claim-kit.py"),
                "--kit",
                str(kit_dir),
                "--target",
                str(OS),
            ],
            cwd=str(OS),
            capture_output=True,
            text=True,
        )
        assert proc.returncode != 0
        assert "monorepo" in (proc.stderr + proc.stdout).lower()
        print("PASS: refuse claim into OAW OS tree")

    print("all Track C self-checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
