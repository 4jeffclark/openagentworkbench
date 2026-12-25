"""SSH install / apply / validate / smoke against an OpenClaw host."""

from __future__ import annotations

import json
import os
import base64
import shlex
import subprocess
from pathlib import Path
from typing import Any

# MVP2 Appendix E — install runtime without interactive onboard.
OPENCLAW_INSTALL_CMD = (
    "curl -fsSL --proto '=https' --tlsv1.2 https://openclaw.ai/install.sh "
    "| bash -s -- --no-prompt --no-onboard"
)

# Non-interactive SSH uses bash -lc, which sources .bashrc but returns early on the
# interactive-only guard — so ~/.npm-global/bin (where install.sh puts openclaw) is
# often missing from PATH. Always prepend known agent1 bin dirs.
REMOTE_PATH_BOOTSTRAP = (
    'export PATH="$HOME/.npm-global/bin:$HOME/.local/bin:$PATH"'
)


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
    cmd = ["scp", "-r"]
    if key:
        cmd.extend(["-i", str(key)])
    cmd.extend(["-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=accept-new"])
    return cmd


def run_ssh(bindings: dict[str, Any], remote_command: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    # Login shell + explicit PATH bootstrap (see REMOTE_PATH_BOOTSTRAP).
    inner = f"{REMOTE_PATH_BOOTSTRAP}; {remote_command}"
    wrapped = f"bash -lc {shlex.quote(inner)}"
    cmd = _ssh_base(bindings) + [wrapped]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and proc.returncode != 0:
        raise RemoteError(
            f"ssh failed ({proc.returncode}): {remote_command}\nstdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
        )
    return proc


def openclaw_on_path(bindings: dict[str, Any]) -> bool:
    proc = run_ssh(bindings, "command -v openclaw", check=False)
    if proc.returncode == 0 and bool((proc.stdout or "").strip()):
        return True
    # Fallback: install.sh default location even if PATH bootstrap drifts.
    probe = run_ssh(
        bindings,
        'test -x "$HOME/.npm-global/bin/openclaw"',
        check=False,
    )
    return probe.returncode == 0


def openclaw_config_present(bindings: dict[str, Any]) -> bool:
    proc = run_ssh(bindings, "test -f \"$HOME/.openclaw/openclaw.json\"", check=False)
    return proc.returncode == 0


def install_openclaw(bindings: dict[str, Any], *, force: bool = False) -> dict[str, Any]:
    """Install OpenClaw on the target host (adapter-owned runtime install)."""
    if not force and openclaw_on_path(bindings):
        which = run_ssh(bindings, "command -v openclaw", check=False)
        return {
            "id": "install",
            "skipped": True,
            "reason": "openclaw already on PATH",
            "path": (which.stdout or "").strip(),
            "returncode": 0,
        }

    override = (bindings.get("openclaw") or {}).get("installCommand")
    remote = override or OPENCLAW_INSTALL_CMD
    proc = run_ssh(bindings, remote, check=False)
    result = {
        "id": "install",
        "skipped": False,
        "command": remote,
        "returncode": proc.returncode,
        "stdout": (proc.stdout or "")[-4000:],
        "stderr": (proc.stderr or "")[-2000:],
    }
    if proc.returncode != 0:
        raise RemoteError(f"OpenClaw install failed: {proc.stderr or proc.stdout}")
    if not openclaw_on_path(bindings):
        raise RemoteError(
            "OpenClaw install finished but `openclaw` is still not on PATH for a login shell"
        )
    which = run_ssh(bindings, "command -v openclaw", check=False)
    result["path"] = (which.stdout or "").strip()
    return result


def apply_workspace(bindings: dict[str, Any], staging_dir: Path) -> list[str]:
    """Copy rendered workspace markdown onto the target OpenClaw workspace."""
    target = bindings["target"]
    user = target.get("sshUser", "agent1")
    host = target["host"]
    remote_ws = target.get("remoteWorkspace", "/home/agent/.openclaw/workspace")
    local_ws = staging_dir / "workspace"
    run_ssh(bindings, f"mkdir -p {shlex.quote(remote_ws)}")
    applied: list[str] = []
    for name in ("IDENTITY.md", "SOUL.md", "AGENTS.md"):
        src = local_ws / name
        if not src.is_file():
            raise FileNotFoundError(f"Missing staged file: {src}")
        dest = f"{user}@{host}:{remote_ws}/{name}"
        cmd = _scp_base(bindings) + [str(src), dest]
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if proc.returncode != 0:
            raise RemoteError(f"scp failed for {name}: {proc.stderr}")
        applied.append(f"{remote_ws}/{name}")
    return applied


def run_onboard(bindings: dict[str, Any], staging_dir: Path) -> dict[str, Any]:
    plan = json.loads((staging_dir / "cli-plan.json").read_text(encoding="utf-8"))
    onboard = plan["onboard"]["argv"]
    env_exports = []
    for item in plan["onboard"].get("envPassthrough") or []:
        name = item["name"]
        val = os.environ.get(name)
        if val:
            env_exports.append(f"export {name}={shlex.quote(val)}")
        elif not item.get("optional", True):
            raise RemoteError(f"Required env {name} not set for onboard")
    remote = " && ".join(env_exports + [" ".join(shlex.quote(a) for a in onboard)])
    proc = run_ssh(bindings, remote, check=False)
    result = {
        "id": "onboard",
        "returncode": proc.returncode,
        "stdout": (proc.stdout or "")[-4000:],
        "stderr": (proc.stderr or "")[-2000:],
    }
    if proc.returncode != 0:
        raise RemoteError(f"onboard failed: {proc.stderr or proc.stdout}")
    return result


def apply_config_steps(bindings: dict[str, Any], staging_dir: Path) -> list[dict[str, Any]]:
    """Execute cli-plan.json config steps over SSH. Does not merge-patch openclaw.json."""
    plan = json.loads((staging_dir / "cli-plan.json").read_text(encoding="utf-8"))
    results: list[dict[str, Any]] = []
    for step in plan["steps"]:
        if step.get("action") == "sync_session_models" or step["id"] == "sync_session_models":
            results.append(sync_session_model_pins(bindings))
            continue
        argv = step["argv"]
        remote = " ".join(shlex.quote(a) for a in argv)
        proc = run_ssh(bindings, remote, check=False)
        results.append(
            {
                "id": step["id"],
                "argv": argv,
                "returncode": proc.returncode,
                "stdout": (proc.stdout or "")[-2000:],
                "stderr": (proc.stderr or "")[-1000:],
            }
        )
        if proc.returncode != 0:
            raise RemoteError(f"CLI step {step['id']} failed: {proc.stderr or proc.stdout}")
    return results


def sync_session_model_pins(bindings: dict[str, Any]) -> dict[str, Any]:
    """Re-pin Control UI / webchat session models to bindings modelId.

    OpenClaw stores a per-session model in agents/<agent>/sessions/sessions.json.
    New dashboard sessions inherit the previous pin, so flipping
    agents.defaults.model.primary alone leaves Control UI on the old model.
    """
    from .render import custom_provider_id

    inf = bindings["inference"]
    provider_id = custom_provider_id(inf["baseUrl"])
    model_id = str(inf["modelId"])
    agent = bindings.get("openclaw", {}).get("agentName", "main")
    remote = f"""
python3 - <<'PY'
import json
from pathlib import Path
provider = {json.dumps(provider_id)}
model = {json.dumps(model_id)}
path = Path.home() / ".openclaw" / "agents" / {json.dumps(agent)} / "sessions" / "sessions.json"
if not path.is_file():
    print(json.dumps({{"synced": 0, "reason": "no sessions.json"}}))
    raise SystemExit(0)
data = json.loads(path.read_text(encoding="utf-8"))
synced = 0
for key, entry in data.items():
    if not isinstance(entry, dict):
        continue
    sticky = (
        entry.get("modelProvider") == provider
        or key.endswith(":main")
        or ":dashboard:" in key
        or (entry.get("lastChannel") == "webchat")
    )
    if not sticky:
        continue
    if entry.get("model") == model and entry.get("modelProvider") == provider:
        continue
    entry["model"] = model
    entry["modelProvider"] = provider
    synced += 1
path.write_text(json.dumps(data, indent=2) + "\\n", encoding="utf-8")
print(json.dumps({{"synced": synced, "provider": provider, "model": model}}))
PY
"""
    proc = run_ssh(bindings, remote, check=False)
    result = {
        "id": "sync_session_models",
        "returncode": proc.returncode,
        "stdout": (proc.stdout or "")[-2000:],
        "stderr": (proc.stderr or "")[-1000:],
    }
    if proc.returncode != 0:
        raise RemoteError(
            f"sync_session_models failed: {proc.stderr or proc.stdout}"
        )
    return result


def apply_full(
    bindings: dict[str, Any],
    staging_dir: Path,
    *,
    forged: dict[str, Any] | None = None,
    skip_install: bool = False,
    skip_onboard: bool = False,
    skip_connectivity: bool = False,
    skip_host_provision: bool = False,
    skip_device_approve: bool = False,
    force_install: bool = False,
    force_onboard: bool = False,
    force_host_provision: bool = False,
) -> dict[str, Any]:
    """Greenfield-aware apply: install -> connectivity -> onboard -> workspace -> config -> host TLS -> devices."""
    # Late import avoids cycle: connectivity -> remote.run_ssh.
    from .connectivity import enact_connectivity

    summary: dict[str, Any] = {"phases": []}

    if skip_install:
        summary["phases"].append({"id": "install", "skipped": True, "reason": "skip_install"})
    else:
        summary["phases"].append(install_openclaw(bindings, force=force_install))

    if skip_connectivity:
        summary["phases"].append(
            {"id": "connectivity", "skipped": True, "reason": "skip_connectivity"}
        )
    else:
        summary["phases"].append(enact_connectivity(bindings, forged))

    need_onboard = force_onboard or not openclaw_config_present(bindings)
    if skip_onboard:
        summary["phases"].append({"id": "onboard", "skipped": True, "reason": "skip_onboard"})
    elif need_onboard:
        summary["phases"].append(run_onboard(bindings, staging_dir))
    else:
        summary["phases"].append(
            {
                "id": "onboard",
                "skipped": True,
                "reason": "openclaw.json already present",
            }
        )

    files = apply_workspace(bindings, staging_dir)
    summary["workspaceFiles"] = files
    summary["phases"].append({"id": "workspace", "files": files})

    config_results = apply_config_steps(bindings, staging_dir)
    summary["phases"].extend(config_results)

    if skip_host_provision:
        summary["phases"].append(
            {"id": "provision_host", "skipped": True, "reason": "skip_host_provision"}
        )
    else:
        summary["phases"].append(
            provision_host(bindings, force=force_host_provision)
        )

    hp = bindings.get("hostProvision") or {}
    auto_approve = hp.get("autoApproveDevices", True) is not False
    wait_devices = int(hp.get("deviceApproveWaitSeconds") or 0)
    if skip_device_approve or not auto_approve:
        reason = "skip_device_approve" if skip_device_approve else "autoApproveDevices=false"
        summary["phases"].append(
            {"id": "approve_devices", "skipped": True, "reason": reason}
        )
    else:
        summary["phases"].append(
            approve_devices(
                bindings,
                wait_seconds=wait_devices,
                latest_only=False,
                control_ui_only=True,
            )
        )
    return summary


def public_https_origin(bindings: dict[str, Any]) -> str:
    hp = bindings.get("hostProvision") or {}
    origin = hp.get("publicHttpsOrigin") or f"https://{bindings['target']['host']}"
    return str(origin).rstrip("/")


def caddy_tls_enabled(bindings: dict[str, Any]) -> bool:
    """Forge-independent default: enable Caddy TLS unless bindings explicitly disable it."""
    hp = bindings.get("hostProvision") or {}
    return hp.get("caddyTlsTerminator", True) is not False


def provision_host(bindings: dict[str, Any], *, force: bool = False) -> dict[str, Any]:
    """provisionHostRequirements: Caddy TLS terminator (Appendix E), forge-independent."""
    if not caddy_tls_enabled(bindings):
        return {
            "id": "provision_host",
            "skipped": True,
            "reason": "hostProvision.caddyTlsTerminator=false",
            "returncode": 0,
        }

    origin = public_https_origin(bindings)
    caddyfile = f"{origin} {{\n\ttls internal\n\treverse_proxy 127.0.0.1:18789\n}}\n"

    if not force:
        probe = run_ssh(
            bindings,
            "systemctl is-active caddy >/dev/null 2>&1 "
            "&& test -f /etc/caddy/Caddyfile "
            f"&& grep -F {shlex.quote(origin)} /etc/caddy/Caddyfile >/dev/null",
            check=False,
        )
        if probe.returncode == 0:
            return {
                "id": "provision_host",
                "skipped": True,
                "reason": "caddy already active with matching origin",
                "publicHttpsOrigin": origin,
                "controlUiUrl": f"{origin}/",
                "returncode": 0,
            }

    # Appendix E Caddy install + Caddyfile (sudo; sandbox agent1 is NOPASSWD-capable).
    # Non-interactive SSH has no /dev/tty — gpg must use --batch/--no-tty.
    b64 = base64.b64encode(caddyfile.encode("utf-8")).decode("ascii")
    remote = f"""
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
if ! command -v caddy >/dev/null 2>&1; then
  sudo -E apt-get update
  sudo -E apt-get install -y debian-keyring debian-archive-keyring apt-transport-https curl
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' \
    | sudo gpg --batch --yes --no-tty --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' \
    | sudo tee /etc/apt/sources.list.d/caddy-stable.list >/dev/null
  sudo -E apt-get update
  sudo -E apt-get install -y caddy
fi
echo {shlex.quote(b64)} | base64 -d | sudo tee /etc/caddy/Caddyfile >/dev/null
sudo caddy validate --config /etc/caddy/Caddyfile
sudo systemctl enable caddy >/dev/null 2>&1 || true
sudo systemctl reload caddy || sudo systemctl restart caddy
systemctl is-active caddy
sudo ss -lntp | grep -E ':443|:80' || true
caddy version || true
""".strip()

    proc = run_ssh(bindings, remote, check=False)
    result = {
        "id": "provision_host",
        "skipped": False,
        "publicHttpsOrigin": origin,
        "controlUiUrl": f"{origin}/",
        "returncode": proc.returncode,
        "stdout": (proc.stdout or "")[-4000:],
        "stderr": (proc.stderr or "")[-2000:],
    }
    if proc.returncode != 0:
        raise RemoteError(
            f"provision-host (Caddy TLS) failed: {proc.stderr or proc.stdout}"
        )
    active = run_ssh(bindings, "systemctl is-active caddy", check=False)
    if (active.stdout or "").strip() != "active":
        raise RemoteError("Caddy installed but systemctl is-active caddy is not active")
    return result


def control_ui_url(bindings: dict[str, Any]) -> dict[str, Any]:
    """Return HTTPS Control UI URL (token from remote openclaw.json)."""
    origin = public_https_origin(bindings)
    proc = run_ssh(
        bindings,
        "python3 -c \"import json;from pathlib import Path;"
        "c=json.loads(Path.home().joinpath('.openclaw/openclaw.json').read_text());"
        "print(c['gateway']['auth']['token'])\"",
        check=False,
    )
    token = (proc.stdout or "").strip()
    url = f"{origin}/?token={token}" if token else f"{origin}/"
    return {
        "publicHttpsOrigin": origin,
        "controlUiUrl": url,
        "tokenPresent": bool(token),
        "notes": (
            "Accept tls internal warning once. "
            "If pairing is pending, run approve-devices (or open UI then approve-devices --wait)."
        ),
    }


def validate_remote(bindings: dict[str, Any]) -> dict[str, Any]:
    checks = {}
    for label, remote in (
        ("config_validate", "openclaw config validate"),
        ("gateway_status", "openclaw gateway status"),
    ):
        proc = run_ssh(bindings, remote, check=False)
        checks[label] = {
            "returncode": proc.returncode,
            "stdout": (proc.stdout or "")[-2000:],
            "stderr": (proc.stderr or "")[-1000:],
            "ok": proc.returncode == 0,
        }
    if caddy_tls_enabled(bindings):
        origin = public_https_origin(bindings)
        proc = run_ssh(
            bindings,
            "systemctl is-active caddy >/dev/null 2>&1 "
            f"&& grep -F {shlex.quote(origin)} /etc/caddy/Caddyfile >/dev/null",
            check=False,
        )
        checks["caddy_tls"] = {
            "returncode": proc.returncode,
            "stdout": (proc.stdout or "")[-500:],
            "stderr": (proc.stderr or "")[-500:],
            "ok": proc.returncode == 0,
            "publicHttpsOrigin": origin,
        }
    return checks


def smoke_remote(bindings: dict[str, Any], forged: dict[str, Any]) -> dict[str, Any]:
    smoke = bindings.get("smoke") or {}
    marker = forged.get("context", {}).get("smokeMarker") or smoke.get("expectSubstring", "")
    message = smoke.get("message") or (
        f"Reply with only this exact phrase and nothing else: {marker}"
    )
    chat = chat_remote(bindings, message)
    expect = smoke.get("expectSubstring") or marker
    reply_text = chat.get("replyText") or ""
    haystack = f"{reply_text}\n{chat.get('stdout') or ''}"
    found = expect in haystack if expect else chat["returncode"] == 0
    return {
        "returncode": chat["returncode"],
        "expectSubstring": expect,
        "found": found,
        "ok": chat["returncode"] == 0 and found,
        "replyText": reply_text,
        "stdout": (chat.get("stdout") or "")[-4000:],
        "stderr": (chat.get("stderr") or "")[-1000:],
        "notes": "If found=false but returncode=0, small models may paraphrase; check replyText.",
    }


def chat_remote(bindings: dict[str, Any], message: str) -> dict[str, Any]:
    agent = bindings.get("openclaw", {}).get("agentName", "main")
    import time

    session = f"baseline-suite-{int(time.time() * 1000)}"
    remote = (
        "openclaw agent "
        f"--agent {shlex.quote(agent)} "
        f"--session-id {shlex.quote(session)} "
        f"--message {shlex.quote(message)} "
        "--json"
    )
    proc = run_ssh(bindings, remote, check=False)
    out = proc.stdout or ""
    reply_text = _extract_assistant_text(out)
    return {
        "returncode": proc.returncode,
        "replyText": reply_text,
        "stdout": out,
        "stderr": proc.stderr or "",
    }


def openclaw_runtime_tools(bindings: dict[str, Any]) -> set[str]:
    """Best-effort tool availability for optional suite probes."""
    deny = set((bindings.get("openclaw") or {}).get("toolsDeny") or [])
    if "*" in deny:
        return set()
    # Conservative: only claim file if not denied.
    tools: set[str] = set()
    if "group:fs" not in deny and "write" not in deny and "read" not in deny:
        tools.add("file")
    return tools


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

    runtime_tools = openclaw_runtime_tools(bindings)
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
        "runtime": "openclaw",
        "results": results,
        "summary": summary,
        "ok": summary["ok"],
    }


def _extract_assistant_text(stdout: str) -> str:
    try:
        data = json.loads(stdout)
    except json.JSONDecodeError:
        return ""
    payloads = (data.get("result") or {}).get("payloads") or []
    texts = [p.get("text") for p in payloads if isinstance(p, dict) and p.get("text")]
    if texts:
        return "\n".join(texts)
    meta = (data.get("result") or {}).get("meta") or {}
    return str(meta.get("finalAssistantVisibleText") or meta.get("finalAssistantRawText") or "")


def print_host_checklist(bindings: dict[str, Any]) -> str:
    hp = bindings.get("hostProvision") or {}
    origin = public_https_origin(bindings)
    host = bindings.get("target", {}).get("host")
    lines = [
        "Host provision notes:",
        f"- Target: {host}",
        f"- Caddy TLS terminator (default on): {caddy_tls_enabled(bindings)}",
        f"- Public HTTPS origin: {origin}",
        "- Applied by: provision-host (also default in materialize-instance)",
        "- Keep gateway.bind=loopback; Caddy terminates TLS to 127.0.0.1:18789",
        "- Device pairing: approve-control-ui --host <ip> (one-shot Control UI only)",
        f"- Control UI: {origin}/?token=<gateway-token>  (use show-control-ui-url)",
    ]
    if hp.get("notes"):
        lines.append(f"- Bindings notes: {hp['notes']}")
    return "\n".join(lines)


def list_devices(bindings: dict[str, Any]) -> dict[str, Any]:
    proc = run_ssh(bindings, "openclaw devices list --json", check=False)
    if proc.returncode != 0:
        raise RemoteError(f"devices list failed: {proc.stderr or proc.stdout}")
    try:
        data = json.loads(proc.stdout or "{}")
    except json.JSONDecodeError as exc:
        raise RemoteError(f"devices list returned non-JSON: {proc.stdout}") from exc
    if not isinstance(data, dict):
        raise RemoteError("devices list JSON was not an object")
    return data


def is_control_ui_pairing(req: dict[str, Any]) -> bool:
    """True for Control UI / webchat gateway operator pairings (not arbitrary nodes)."""
    client_id = str(req.get("clientId") or "").lower()
    mode = str(req.get("clientMode") or "").lower()
    if client_id in {"openclaw-control-ui"} or client_id.endswith("control-ui"):
        return True
    if mode in {"webchat"}:
        return True
    return False


def approve_devices(
    bindings: dict[str, Any],
    *,
    wait_seconds: int = 0,
    latest_only: bool = False,
    control_ui_only: bool = True,
    poll_seconds: float = 2.0,
) -> dict[str, Any]:
    """Approve pending device pairing requests (keeps device auth enabled).

    By default only Control UI / webchat gateway pairings are approved. Use
    control_ui_only=False to approve every pending request.
    """
    import time

    deadline = time.time() + max(0, int(wait_seconds))
    pending: list[dict[str, Any]] = []
    while True:
        data = list_devices(bindings)
        raw = list(data.get("pending") or [])
        pending = [r for r in raw if is_control_ui_pairing(r)] if control_ui_only else raw
        if pending:
            break
        if time.time() >= deadline:
            break
        time.sleep(poll_seconds)

    scope = "control-ui" if control_ui_only else "all"
    if not pending:
        return {
            "id": "approve_devices",
            "skipped": True,
            "reason": f"no pending {scope} device pairing requests",
            "waitSeconds": wait_seconds,
            "controlUiOnly": control_ui_only,
            "approved": [],
            "returncode": 0,
        }

    pending_sorted = sorted(pending, key=lambda r: int(r.get("ts") or 0), reverse=True)
    targets = pending_sorted[:1] if latest_only else pending_sorted
    approved: list[dict[str, Any]] = []
    for req in targets:
        request_id = req.get("requestId")
        if not request_id:
            continue
        proc = run_ssh(
            bindings,
            f"openclaw devices approve {shlex.quote(str(request_id))} --json",
            check=False,
        )
        entry = {
            "requestId": request_id,
            "deviceId": req.get("deviceId"),
            "clientId": req.get("clientId"),
            "clientMode": req.get("clientMode"),
            "platform": req.get("platform"),
            "returncode": proc.returncode,
            "stdout": (proc.stdout or "")[-1000:],
            "stderr": (proc.stderr or "")[-500:],
        }
        if proc.returncode != 0:
            raise RemoteError(
                f"devices approve {request_id} failed: {proc.stderr or proc.stdout}"
            )
        approved.append(entry)

    return {
        "id": "approve_devices",
        "skipped": False,
        "waitSeconds": wait_seconds,
        "controlUiOnly": control_ui_only,
        "approved": approved,
        "returncode": 0,
    }
