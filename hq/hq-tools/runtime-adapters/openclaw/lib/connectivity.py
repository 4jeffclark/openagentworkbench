"""HQ connectivity enactment from forged connectivity capability classes (MVP3.3).

Foundry/Forge declare intent (``hq_administration``, ``oaw_employee_sysadmin``).
HQ maps those classes to compound enactments here. Secrets are support materials
fetched via OpenBao — never from cast/forge.
"""

from __future__ import annotations

import base64
import os
import shlex
import tempfile
from pathlib import Path
from typing import Any

import sys

from .openbao import OpenBaoError, fetch_ops_ssh_private_key
from .remote import RemoteError, run_ssh

_HQ_TOOLS = Path(__file__).resolve().parents[3]
if str(_HQ_TOOLS) not in sys.path:
    sys.path.insert(0, str(_HQ_TOOLS))
from lib.paths import instance_name  # noqa: E402


def _brand() -> str:
    try:
        return instance_name()
    except Exception:
        return "Open Agent Workbench"


def _target_user(bindings: dict[str, Any]) -> str:
    target = bindings.get("target") or {}
    return str(target.get("user") or target.get("remoteUser") or "agent")


def _target_home(bindings: dict[str, Any]) -> str:
    target = bindings.get("target") or {}
    home = target.get("remoteHome")
    if home:
        return str(home)
    return f"/home/{_target_user(bindings)}"


def _normalize_key(key_text: str) -> str:
    normalized = key_text.replace("\r\n", "\n").replace("\r", "\n")
    if not normalized.endswith("\n"):
        normalized += "\n"
    return normalized


def _derive_public_key(private_key: str) -> str:
    """Derive OpenSSH public key line from private key material."""
    with tempfile.NamedTemporaryFile("w", delete=False, encoding="utf-8") as fh:
        fh.write(_normalize_key(private_key))
        path = Path(fh.name)
    try:
        path.chmod(0o600)
        import subprocess

        proc = subprocess.run(
            ["ssh-keygen", "-y", "-f", str(path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode != 0:
            raise RemoteError(
                f"ssh-keygen -y failed deriving public key: {proc.stderr or proc.stdout}"
            )
        pub = (proc.stdout or "").strip()
        if not pub.startswith(("ssh-", "ecdsa-", "sk-")):
            raise RemoteError("derived public key looks invalid")
        return pub
    finally:
        try:
            path.unlink()
        except OSError:
            pass


def _enact_hq_administration(bindings: dict[str, Any], private_key: str) -> dict[str, Any]:
    """Ensure this host trusts HQ ops key for inbound administration."""
    pub = _derive_public_key(private_key)
    marker = os.environ.get("OAW_SSH_KEY_COMMENT", "oaw-access@example.invalid")
    # Prefer comment match; also match key body if comment differs.
    key_body = pub.split()[1] if len(pub.split()) >= 2 else pub
    remote = f"""
set -euo pipefail
mkdir -p "$HOME/.ssh"
chmod 700 "$HOME/.ssh"
touch "$HOME/.ssh/authorized_keys"
chmod 600 "$HOME/.ssh/authorized_keys"
if grep -qF {shlex.quote(key_body)} "$HOME/.ssh/authorized_keys"; then
  echo ALREADY
else
  printf '%s\\n' {shlex.quote(pub)} >> "$HOME/.ssh/authorized_keys"
  echo ADDED
fi
"""
    proc = run_ssh(bindings, remote, check=False)
    if proc.returncode != 0:
        raise RemoteError(
            f"hq_administration enact failed: {proc.stderr or proc.stdout}"
        )
    out = (proc.stdout or "").strip().splitlines()
    status = out[-1] if out else "unknown"
    return {
        "class": "hq_administration",
        "status": status,
        "authorized_keys": "$HOME/.ssh/authorized_keys",
        "marker": marker,
    }


def _peer_blocks(bindings: dict[str, Any]) -> str:
    """Build SSH config Host blocks for peers (HQ binding knowledge)."""
    enactment = bindings.get("connectivityEnactment") or {}
    peers = enactment.get("peers") or []
    self_host = str((bindings.get("target") or {}).get("host") or "")
    identity = enactment.get("sshKeyRemotePath", f"{_target_home(bindings)}/.ssh/oaw-access")
    user = _target_user(bindings)
    brand = _brand()
    blocks: list[str] = [
        f"# {brand} HQ connectivity enactment (oaw_employee_sysadmin)",
        "# Managed by OpenClaw adapter — do not hand-edit for MVP proofs.",
        "",
    ]
    for peer in peers:
        host = str(peer.get("host") or "")
        alias = str(peer.get("alias") or host)
        if not host or host == self_host:
            continue
        blocks.extend(
            [
                f"Host {alias}",
                f"    HostName {host}",
                f"    User {user}",
                f"    IdentityFile {identity}",
                "    IdentitiesOnly yes",
                "    StrictHostKeyChecking accept-new",
                "",
            ]
        )
    return "\n".join(blocks)


def _enact_oaw_employee_sysadmin(
    bindings: dict[str, Any], private_key: str
) -> dict[str, Any]:
    """Install HQ ops private key + peer SSH config for outbound employee sysadmin."""
    enactment = bindings.get("connectivityEnactment") or {}
    key_path = enactment.get("sshKeyRemotePath", f"{_target_home(bindings)}/.ssh/oaw-access")
    config_path = enactment.get("sshConfigRemotePath", f"{_target_home(bindings)}/.ssh/config")
    key_b64 = base64.b64encode(_normalize_key(private_key).encode("utf-8")).decode("ascii")
    cfg_b64 = base64.b64encode(_peer_blocks(bindings).encode("utf-8")).decode("ascii")
    remote = f"""
set -euo pipefail
mkdir -p "$HOME/.ssh"
chmod 700 "$HOME/.ssh"
python3 - <<'PY'
import base64, pathlib
key = base64.b64decode({key_b64!r})
cfg = base64.b64decode({cfg_b64!r})
key_path = pathlib.Path({key_path!r})
cfg_path = pathlib.Path({config_path!r})
key_path.write_bytes(key)
key_path.chmod(0o600)
# Merge: replace OAW-managed block or append full config if no prior OAW marker.
text = cfg.decode()
marker = {f"# {_brand()} HQ connectivity enactment"!r}
existing = cfg_path.read_text(encoding="utf-8") if cfg_path.is_file() else ""
if marker in existing:
    pre = existing.split(marker)[0].rstrip() + "\\n\\n"
    cfg_path.write_text(pre + text, encoding="utf-8")
else:
    if existing and not existing.endswith("\\n"):
        existing += "\\n"
    cfg_path.write_text(existing + ("\\n" if existing else "") + text, encoding="utf-8")
cfg_path.chmod(0o600)
print("KEY_BYTES", len(key))
print("CFG_BYTES", len(text.encode()))
PY
"""
    proc = run_ssh(bindings, remote, check=False)
    if proc.returncode != 0:
        raise RemoteError(
            f"oaw_employee_sysadmin enact failed: {proc.stderr or proc.stdout}"
        )
    return {
        "class": "oaw_employee_sysadmin",
        "status": "installed",
        "sshKeyRemotePath": key_path,
        "sshConfigRemotePath": config_path,
        "stdout_tail": (proc.stdout or "")[-500:],
    }


def enact_connectivity(
    bindings: dict[str, Any],
    forged: dict[str, Any] | None,
) -> dict[str, Any]:
    """Enact forged connectivity classes on the target host.

    Unknown classes raise. Empty connectivity is a no-op skip.
    """
    classes = list((forged or {}).get("connectivity") or [])
    if not classes:
        return {
            "id": "connectivity",
            "skipped": True,
            "reason": "no connectivity classes on forged definition",
        }

    try:
        private_key = fetch_ops_ssh_private_key(bindings)
    except OpenBaoError as exc:
        raise RemoteError(f"connectivity enactment needs OpenBao ops key: {exc}") from exc

    results: list[dict[str, Any]] = []
    for cls in classes:
        if cls == "hq_administration":
            results.append(_enact_hq_administration(bindings, private_key))
        elif cls == "oaw_employee_sysadmin":
            results.append(_enact_oaw_employee_sysadmin(bindings, private_key))
        else:
            raise RemoteError(f"unsupported connectivity class: {cls}")

    return {
        "id": "connectivity",
        "skipped": False,
        "classes": classes,
        "results": results,
        "returncode": 0,
    }
