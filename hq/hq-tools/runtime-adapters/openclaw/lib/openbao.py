"""OpenBao secret injection for adapter materialize (MVP3.3).

Fetches the HQ ops SSH private key via AppRole and writes a temp key file.
Does not log secret values.

Bindings shape (optional)::

  "openbao": {
    "enabled": true,
    "addr": "https://127.0.0.1:8200",
    "skipVerify": true,
    "roleIdFile": "/home/agent/.openbao/hq-materialize.role_id",
    "secretIdFile": "/home/agent/.openbao/hq-materialize.secret_id",
    "sshSecretPath": "secret/oaw/ssh/ops",
    "sshSecretField": "private_key",
    "viaSsh": {
      "host": "192.0.2.13",
      "sshUser": "agent1",
      "sshKeyPath": null
    }
  }

When ``viaSsh`` is set, ``bao`` runs on that host (hq-host) so OpenBao can stay
loopback-only. The viaSsh hop may use an operator workstation key; field SSH
to the agent host uses the OpenBao-issued key.
"""

from __future__ import annotations

import atexit
import json
import os
import shlex
import subprocess
import tempfile
from pathlib import Path
from typing import Any

_TEMP_KEY_PATHS: list[Path] = []


class OpenBaoError(RuntimeError):
    pass


def _expand(path: str | None) -> str | None:
    if path is None:
        return None
    return os.path.expanduser(str(path))


def _cleanup_temp_keys() -> None:
    for path in list(_TEMP_KEY_PATHS):
        try:
            path.unlink(missing_ok=True)  # type: ignore[call-arg]
        except TypeError:
            if path.exists():
                path.unlink()
        except OSError:
            pass
    _TEMP_KEY_PATHS.clear()


atexit.register(_cleanup_temp_keys)


def _run(cmd: list[str], *, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )


def _bao_env(cfg: dict[str, Any]) -> dict[str, str]:
    env = os.environ.copy()
    env["BAO_ADDR"] = str(cfg.get("addr") or "https://127.0.0.1:8200")
    if cfg.get("skipVerify", True):
        env["BAO_SKIP_VERIFY"] = "1"
    return env


def _approle_login_local(cfg: dict[str, Any]) -> str:
    role_id = Path(_expand(cfg["roleIdFile"])).read_text(encoding="utf-8").strip()
    secret_id = Path(_expand(cfg["secretIdFile"])).read_text(encoding="utf-8").strip()
    env = _bao_env(cfg)
    proc = _run(
        [
            "bao",
            "write",
            "-format=json",
            "auth/approle/login",
            f"role_id={role_id}",
            f"secret_id={secret_id}",
        ],
        env=env,
    )
    if proc.returncode != 0:
        raise OpenBaoError(f"approle login failed: {proc.stderr or proc.stdout}")
    data = json.loads(proc.stdout)
    token = ((data.get("auth") or {}).get("client_token")) or ""
    if not token:
        raise OpenBaoError("approle login returned empty client_token")
    return token


def _kv_get_field_local(cfg: dict[str, Any], token: str, path: str, field: str) -> str:
    env = _bao_env(cfg)
    env["BAO_TOKEN"] = token
    proc = _run(["bao", "kv", "get", "-format=json", path], env=env)
    if proc.returncode != 0:
        raise OpenBaoError(f"kv get {path} failed: {proc.stderr or proc.stdout}")
    data = json.loads(proc.stdout)
    payload = ((data.get("data") or {}).get("data") or {})
    value = payload.get(field)
    if not isinstance(value, str) or not value.strip():
        raise OpenBaoError(f"kv get {path}: missing/empty field {field}")
    return value


def _fetch_ssh_private_key_via_remote(cfg: dict[str, Any], via: dict[str, Any]) -> str:
    """Run AppRole+kv get on hq-host (or other viaSsh host); return private key text."""
    host = via["host"]
    user = via.get("sshUser", "agent1")
    key = _expand(via.get("sshKeyPath"))
    role_id_file = cfg.get("roleIdFile", "/home/agent/.openbao/hq-materialize.role_id")
    secret_id_file = cfg.get("secretIdFile", "/home/agent/.openbao/hq-materialize.secret_id")
    secret_path = cfg.get("sshSecretPath", "secret/oaw/ssh/ops")
    secret_field = cfg.get("sshSecretField", "private_key")
    addr = cfg.get("addr", "https://127.0.0.1:8200")
    skip = "1" if cfg.get("skipVerify", True) else "0"

    remote_py = f"""
import json, os, subprocess, sys
os.environ["BAO_ADDR"] = {addr!r}
if {skip!r} == "1":
    os.environ["BAO_SKIP_VERIFY"] = "1"
role_id = open({role_id_file!r}).read().strip()
secret_id = open({secret_id_file!r}).read().strip()
login = subprocess.run(
    ["bao", "write", "-format=json", "auth/approle/login",
     f"role_id={{role_id}}", f"secret_id={{secret_id}}"],
    capture_output=True, text=True,
)
if login.returncode != 0:
    sys.stderr.write(login.stderr or login.stdout)
    sys.exit(2)
token = json.loads(login.stdout)["auth"]["client_token"]
os.environ["BAO_TOKEN"] = token
got = subprocess.run(
    ["bao", "kv", "get", "-format=json", {secret_path!r}],
    capture_output=True, text=True,
)
if got.returncode != 0:
    sys.stderr.write(got.stderr or got.stdout)
    sys.exit(3)
val = json.loads(got.stdout)["data"]["data"][{secret_field!r}]
if not isinstance(val, str) or not val.strip():
    sys.stderr.write("empty secret field\\n")
    sys.exit(4)
sys.stdout.write(val)
"""
    remote_cmd = f"python3 -c {shlex.quote(remote_py)}"
    ssh_cmd = ["ssh", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=accept-new"]
    if key:
        ssh_cmd.extend(["-i", key])
    ssh_cmd.append(f"{user}@{host}")
    ssh_cmd.append(remote_cmd)
    proc = _run(ssh_cmd)
    if proc.returncode != 0:
        raise OpenBaoError(
            f"viaSsh OpenBao fetch failed ({proc.returncode}): {proc.stderr or proc.stdout}"
        )
    key_text = proc.stdout
    if not key_text.strip():
        raise OpenBaoError("viaSsh OpenBao fetch returned empty private_key")
    return key_text


def _write_temp_key(key_text: str) -> Path:
    # Normalize newlines for OpenSSH.
    normalized = key_text.replace("\r\n", "\n").replace("\r", "\n")
    if not normalized.endswith("\n"):
        normalized += "\n"
    fd, name = tempfile.mkstemp(prefix="oaw-openbao-ssh-", suffix=".key")
    path = Path(name)
    try:
        os.write(fd, normalized.encode("utf-8"))
    finally:
        os.close(fd)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    _TEMP_KEY_PATHS.append(path)
    return path


def fetch_ops_ssh_private_key(bindings: dict[str, Any]) -> str:
    """Fetch HQ ops SSH private key material via OpenBao (AppRole). Never logs the value."""
    cfg = bindings.get("openbao") or {}
    if not cfg.get("enabled"):
        raise OpenBaoError("openbao.enabled is required to fetch ops SSH private key")
    via = cfg.get("viaSsh")
    if via:
        return _fetch_ssh_private_key_via_remote(cfg, via)
    token = _approle_login_local(cfg)
    return _kv_get_field_local(
        cfg,
        token,
        str(cfg.get("sshSecretPath", "secret/oaw/ssh/ops")),
        str(cfg.get("sshSecretField", "private_key")),
    )


def inject_openbao_secrets(bindings: dict[str, Any]) -> dict[str, Any]:
    """Return bindings with target.sshKeyPath filled from OpenBao when enabled.

    If ``target.sshKeyPath`` is already set, OpenBao SSH inject is skipped
    (explicit path wins). Mutates a shallow copy of target.
    """
    cfg = bindings.get("openbao") or {}
    if not cfg.get("enabled"):
        return bindings

    out = dict(bindings)
    target = dict(out.get("target") or {})
    out["target"] = target

    if target.get("sshKeyPath"):
        return out

    key_text = fetch_ops_ssh_private_key(out)
    path = _write_temp_key(key_text)
    target["sshKeyPath"] = str(path)
    target["sshKeySource"] = "openbao"
    return out
