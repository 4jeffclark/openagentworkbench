"""SSH install / apply / validate / smoke against a Hermes host (MVP4.1).

Enactment follows the MVP4.0 spike: official install.sh, profile, config set,
tools disable, SOUL/AGENTS overwrite, doctor, chat -q.
Never runs ``hermes claw migrate``.
"""

from __future__ import annotations

import base64
import json
import os
import shlex
import subprocess
from pathlib import Path
from typing import Any

HERMES_INSTALL_CMD = (
    "curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash"
)

REMOTE_PATH_BOOTSTRAP = 'export PATH="$HOME/.local/bin:$PATH"'


class RemoteError(RuntimeError):
    pass


def _ssh_base(bindings: dict[str, Any]) -> list[str]:
    target = bindings["target"]
    user = target.get("sshUser", "agent1")
    host = target["host"]
    cmd = ["ssh"]
    key = target.get("sshKeyPath")
    if key:
        cmd.extend(["-i", str(key)])
    cmd.extend(
        [
            "-o",
            "BatchMode=yes",
            "-o",
            "StrictHostKeyChecking=accept-new",
            f"{user}@{host}",
        ]
    )
    return cmd


def _scp_base(bindings: dict[str, Any]) -> list[str]:
    target = bindings["target"]
    key = target.get("sshKeyPath")
    cmd = ["scp"]
    if key:
        cmd.extend(["-i", str(key)])
    cmd.extend(["-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=accept-new"])
    return cmd


def run_ssh(
    bindings: dict[str, Any], remote_command: str, check: bool = True
) -> subprocess.CompletedProcess[str]:
    inner = f"{REMOTE_PATH_BOOTSTRAP}; {remote_command}"
    wrapped = f"bash -lc {shlex.quote(inner)}"
    cmd = _ssh_base(bindings) + [wrapped]
    proc = subprocess.run(
        cmd, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    if check and proc.returncode != 0:
        raise RemoteError(
            f"ssh failed ({proc.returncode}): {remote_command}\n"
            f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
        )
    return proc


def hermes_on_path(bindings: dict[str, Any]) -> bool:
    proc = run_ssh(bindings, "command -v hermes", check=False)
    return proc.returncode == 0 and bool((proc.stdout or "").strip())


def install_hermes(bindings: dict[str, Any], *, force: bool = False) -> dict[str, Any]:
    if not force and hermes_on_path(bindings):
        which = run_ssh(bindings, "command -v hermes", check=False)
        return {
            "id": "install",
            "skipped": True,
            "reason": "hermes already on PATH",
            "path": (which.stdout or "").strip(),
        }
    proc = run_ssh(bindings, HERMES_INSTALL_CMD, check=True)
    which = run_ssh(bindings, "command -v hermes", check=False)
    return {
        "id": "install",
        "skipped": False,
        "path": (which.stdout or "").strip(),
        "stdout": proc.stdout,
        "returncode": proc.returncode,
    }


def _profile_name(bindings: dict[str, Any]) -> str:
    return (bindings.get("hermes") or {}).get("profileName", "baseline")


def _hermes_home(bindings: dict[str, Any]) -> str:
    profile = _profile_name(bindings)
    remote_home = (bindings.get("target") or {}).get("remoteHome", "/home/agent")
    return f"{remote_home}/.hermes/profiles/{profile}"


def profile_exists(bindings: dict[str, Any]) -> bool:
    home = _hermes_home(bindings)
    proc = run_ssh(bindings, f"test -d {shlex.quote(home)}", check=False)
    return proc.returncode == 0


def _scp_to_hermes_home(bindings: dict[str, Any], local: Path, remote_name: str) -> None:
    target = bindings["target"]
    user = target.get("sshUser", "agent1")
    host = target["host"]
    remote = f"{user}@{host}:{_hermes_home(bindings)}/{remote_name}"
    cmd = _scp_base(bindings) + [str(local), remote]
    proc = subprocess.run(
        cmd, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    if proc.returncode != 0:
        raise RemoteError(
            f"scp failed ({proc.returncode}): {local} -> {remote}\n"
            f"stderr:\n{proc.stderr}"
        )


def _resolve_api_key(bindings: dict[str, Any]) -> str | None:
    """Resolve inference API key from env; never from bindings values."""
    inf = bindings.get("inference") or {}
    env_name = inf.get("apiKeyEnv", "OPENAI_API_KEY")
    val = os.environ.get(env_name)
    if val:
        return val
    # LiteLLM often accepts a placeholder when apiKeyOptional.
    if inf.get("apiKeyOptional", True):
        return "not-needed-for-local-litellm"
    return None


def _run_argv(bindings: dict[str, Any], argv: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    remote = " ".join(shlex.quote(a) for a in argv)
    return run_ssh(bindings, remote, check=check)


def apply_cli_plan(
    bindings: dict[str, Any],
    staging: Path,
    *,
    skip_profile: bool = False,
) -> list[dict[str, Any]]:
    plan_path = staging / "cli-plan.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    if plan.get("clawMigrate") == "forbidden":
        # Belt-and-suspenders: never invoke claw migrate even if a step sneaks in.
        for step in plan.get("steps") or []:
            argv = step.get("argv") or []
            if len(argv) >= 2 and argv[0] == "hermes" and argv[1] == "claw":
                raise RemoteError("cli-plan contains forbidden hermes claw step")

    results: list[dict[str, Any]] = []
    profile = _profile_name(bindings)

    for step in plan.get("steps") or []:
        sid = step.get("id", "?")
        action = step.get("action")

        if sid == "profile_create":
            if skip_profile or profile_exists(bindings):
                results.append({"id": sid, "skipped": True, "reason": "profile exists"})
                continue
            proc = _run_argv(bindings, step["argv"], check=True)
            results.append({"id": sid, "returncode": proc.returncode})
            continue

        if sid == "setup_noninteractive_guidance" and step.get("optional"):
            proc = _run_argv(bindings, step["argv"], check=False)
            results.append(
                {
                    "id": sid,
                    "returncode": proc.returncode,
                    "notes": "guidance-only in non-TTY",
                }
            )
            continue

        if sid == "set_api_key_env":
            key = _resolve_api_key(bindings)
            if key is None:
                if step.get("optional"):
                    results.append({"id": sid, "skipped": True, "reason": "no api key"})
                    continue
                raise RemoteError("inference API key required but not in environment")
            env_name = (bindings.get("inference") or {}).get("apiKeyEnv", "OPENAI_API_KEY")
            argv = ["hermes", "-p", profile, "config", "set", env_name, key]
            proc = _run_argv(bindings, argv, check=True)
            results.append({"id": sid, "returncode": proc.returncode, "secretInjected": True})
            continue

        if action == "scp_workspace_file":
            local = staging / step["localRel"]
            if not local.is_file():
                raise RemoteError(f"missing staging file: {local}")
            _scp_to_hermes_home(bindings, local, step["remoteRel"])
            results.append({"id": sid, "file": step["remoteRel"]})
            continue

        argv = step.get("argv")
        if not argv:
            results.append({"id": sid, "skipped": True, "reason": "no argv"})
            continue
        proc = _run_argv(bindings, argv, check=True)
        results.append({"id": sid, "returncode": proc.returncode})

    return results


def apply_full(
    bindings: dict[str, Any],
    staging: Path,
    *,
    forged: dict[str, Any] | None = None,
    skip_install: bool = False,
    skip_connectivity: bool = False,
    force_install: bool = False,
) -> dict[str, Any]:
    phases: list[dict[str, Any]] = []

    if skip_install:
        phases.append({"id": "install", "skipped": True, "reason": "skip_install"})
    else:
        phases.append(install_hermes(bindings, force=force_install))

    # Late import avoids cycle: connectivity -> remote.run_ssh.
    if skip_connectivity or forged is None:
        phases.append(
            {
                "id": "connectivity",
                "skipped": True,
                "reason": "skip_connectivity or no forged",
            }
        )
    else:
        from .connectivity import enact_connectivity

        phases.append(enact_connectivity(bindings, forged))

    step_results = apply_cli_plan(bindings, staging)
    phases.append({"id": "configure_and_materialize", "steps": step_results})
    return {"phases": phases}


def validate_remote(bindings: dict[str, Any]) -> dict[str, Any]:
    profile = _profile_name(bindings)
    proc = run_ssh(bindings, f"hermes -p {shlex.quote(profile)} doctor", check=False)
    return {
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "ok": proc.returncode == 0 and "All checks passed" in (proc.stdout or ""),
    }


def smoke_remote(bindings: dict[str, Any], forged: dict[str, Any]) -> dict[str, Any]:
    profile = _profile_name(bindings)
    smoke = bindings.get("smoke") or {}
    message = smoke.get("message")
    expect = smoke.get("expectSubstring") or (forged.get("context") or {}).get(
        "smokeMarker", ""
    )
    if not message:
        raise RemoteError("bindings.smoke.message is required")

    chat = chat_remote(bindings, message)
    out = (chat.get("stdout") or "") + (chat.get("stderr") or "")
    matched = bool(expect) and expect in out
    return {
        "returncode": chat["returncode"],
        "stdout": chat.get("stdout"),
        "stderr": chat.get("stderr"),
        "expectSubstring": expect,
        "matched": matched,
        "ok": chat["returncode"] == 0 and matched,
    }


def chat_remote(bindings: dict[str, Any], message: str) -> dict[str, Any]:
    profile = _profile_name(bindings)
    b64 = base64.b64encode(message.encode("utf-8")).decode("ascii")
    remote = (
        f"MSG=$(printf '%s' {shlex.quote(b64)} | base64 -d); "
        f"hermes -p {shlex.quote(profile)} chat --quiet -q \"$MSG\""
    )
    proc = run_ssh(bindings, remote, check=False)
    raw = (proc.stdout or "").strip()
    return {
        "returncode": proc.returncode,
        "replyText": _hermes_visible_reply(raw),
        "stdout": proc.stdout or "",
        "stderr": proc.stderr or "",
    }


def _hermes_visible_reply(stdout: str) -> str:
    """Prefer operator-visible answer; drop Hermes Reasoning chrome.

    Hermes often prints a Reasoning box without a footer. In that case keep the
    last plain paragraph (usually the real answer), not the whole transcript.
    """
    visible: list[str] = []
    fallback_plain: list[str] = []
    in_reasoning = False
    for line in (stdout or "").splitlines():
        s = line.strip()
        if "Normalized model" in s:
            continue
        if "Reasoning" in s and s.startswith(("┌", "╭")):
            in_reasoning = True
            continue
        if in_reasoning:
            if s.startswith(("└", "╰")):
                in_reasoning = False
                continue
            # Panel body (with or without │) — only for last-paragraph fallback
            if s.startswith(("│", "|")):
                continue
            fallback_plain.append(s)  # includes "" for blank lines → paragraph breaks
            continue
        if s.startswith(("│", "|", "┌", "└", "╭", "╰")):
            continue
        if s:
            visible.append(line.rstrip())
            fallback_plain.append(s)
        else:
            fallback_plain.append("")
    if visible:
        return "\n".join(visible).strip()
    paras = [p.strip() for p in "\n".join(fallback_plain).split("\n\n") if p.strip()]
    if paras:
        return paras[-1]
    plain = [p for p in fallback_plain if p]
    return plain[-1] if plain else (stdout or "").strip()


def hermes_runtime_tools(bindings: dict[str, Any]) -> set[str]:
    """Tools left enabled after disable list (default disables file+terminal too)."""
    from .render import DEFAULT_DISABLE_TOOLSETS

    hermes = bindings.get("hermes") or {}
    disable = set(hermes.get("disableToolsets") or DEFAULT_DISABLE_TOOLSETS)
    return {"file", "terminal"} - disable


def suite_remote(
    bindings: dict[str, Any],
    forged: dict[str, Any],
    suite: dict[str, Any],
) -> dict[str, Any]:
    import sys
    from pathlib import Path as _Path

    _SHARED = _Path(__file__).resolve().parents[2] / "shared"
    if str(_SHARED) not in sys.path:
        sys.path.insert(0, str(_SHARED))
    import commission_suite as cs

    runtime_tools = hermes_runtime_tools(bindings)
    results: list[dict[str, Any]] = []
    for probe in suite.get("probes") or []:
        skip = cs.should_skip_probe(probe, runtime_tools=runtime_tools)
        if skip:
            results.append(
                {
                    "id": probe.get("id"),
                    "level": probe.get("level"),
                    "severity": probe.get("severity", "hard"),
                    "skipped": True,
                    "skipReason": skip,
                    "ok": True,
                }
            )
            continue
        chat = chat_remote(bindings, probe["message"])
        scored = cs.score_probe(probe, chat.get("replyText") or chat.get("stdout") or "")
        scored["returncode"] = chat["returncode"]
        if chat["returncode"] != 0:
            scored["ok"] = False
            scored["chatError"] = (chat.get("stderr") or "")[-500:]
        results.append(scored)
    summary = cs.summarize_suite(results)
    return {
        "suiteId": suite.get("suiteId"),
        "runtime": "hermes",
        "results": results,
        "summary": summary,
        "ok": summary["ok"],
    }


def print_host_checklist(bindings: dict[str, Any]) -> None:
    target = bindings.get("target") or {}
    hermes = bindings.get("hermes") or {}
    print(f"Host: {target.get('host')}")
    print(f"SSH user: {target.get('sshUser', 'agent1')}")
    print(f"Profile: {hermes.get('profileName', 'baseline')}")
    print(f"HERMES_HOME hint: {_hermes_home(bindings)}")
    print("Operator surface: hermes CLI + hermes doctor (no Control UI in MVP4)")
    if hermes.get("setAsDefaultProfile", True) is not False:
        print("Default profile: hermes profile use <profile> enacted at materialize")
    print("Forbidden: hermes claw migrate on managed path")


def operator_surface_notes(bindings: dict[str, Any]) -> dict[str, Any]:
    return {
        "surface": "cli_doctor",
        "profile": _profile_name(bindings),
        "hermesHome": _hermes_home(bindings),
        "notes": (
            "Hermes has no OpenClaw-style Control UI pathway in MVP4. "
            "Use hermes -p <profile> chat and hermes doctor. Dashboard optional polish."
        ),
    }
