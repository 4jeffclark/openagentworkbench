"""Publish / commit-lock a commission kit (MVP5.12 + gate C).

- Always: contentHash lock
- Optional: local git commit for resolvedCommit
- Optional: GitHub push with **injected** token from env (never from repo files)
  Token env (first match): OAW_GITHUB_TOKEN, GITHUB_TOKEN
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

_HQ_TOOLS = Path(__file__).resolve().parents[3]
if str(_HQ_TOOLS) not in sys.path:
    sys.path.insert(0, str(_HQ_TOOLS))
from lib.paths import instance_name  # noqa: E402

TOKEN_ENV_CANDIDATES = ("OAW_GITHUB_TOKEN", "GITHUB_TOKEN")
_REPO_RE = re.compile(
    r"^(?:https://github\.com/|git@github\.com:)(?P<owner>[^/]+)/(?P<repo>[^/.]+)(?:\.git)?/?$"
)


def resolve_github_token() -> str | None:
    for name in TOKEN_ENV_CANDIDATES:
        val = os.environ.get(name, "").strip()
        if val:
            return val
    return None


def parse_github_repo(repo_url: str) -> tuple[str, str]:
    m = _REPO_RE.match(repo_url.strip())
    if not m:
        raise ValueError(
            f"repo_url must be https://github.com/OWNER/REPO (got {repo_url!r})"
        )
    return m.group("owner"), m.group("repo")


def github_publish_plan(*, repo_url: str, kit_dir: Path) -> dict[str, Any]:
    owner, repo = parse_github_repo(repo_url)
    token_present = resolve_github_token() is not None
    return {
        "mode": "github_push",
        "dryRun": True,
        "owner": owner,
        "repo": repo,
        "repoUrl": f"https://github.com/{owner}/{repo}",
        "kitDir": str(kit_dir),
        "tokenEnvCandidates": list(TOKEN_ENV_CANDIDATES),
        "tokenPresent": token_present,
        "steps": [
            "ensure local git commit (resolvedCommit)",
            "ensure GitHub repo exists (API create if 404)",
            "git push HEAD:main using injected token (not stored in kit or lock)",
            "record repoUrl + resolvedCommit in lock.json",
        ],
        "notes": (
            "Token must be injected via env or Actions secret / OpenBao — "
            "never committed. Use --publish-github --execute to run."
        ),
    }


def _load_lock(kit_dir: Path) -> dict[str, Any]:
    return json.loads((kit_dir / "lock.json").read_text(encoding="utf-8"))


def _save_lock(kit_dir: Path, lock: dict[str, Any]) -> None:
    (kit_dir / "lock.json").write_text(
        json.dumps(lock, indent=2) + "\n", encoding="utf-8"
    )


def _ensure_local_commit(kit_dir: Path, instance_id: str | None) -> str:
    git_dir = kit_dir / ".git"
    if not git_dir.exists():
        subprocess.run(
            ["git", "init"], cwd=str(kit_dir), check=True, capture_output=True
        )
        subprocess.run(
            [
                "git",
                "config",
                "user.email",
                os.environ.get("OAW_KIT_COMMITTER_EMAIL", "hq-kit@example.invalid"),
            ],
            cwd=str(kit_dir),
            check=True,
            capture_output=True,
        )
        subprocess.run(
            [
                "git",
                "config",
                "user.name",
                os.environ.get("OAW_KIT_COMMITTER_NAME", "OAW HQ kit publish"),
            ],
            cwd=str(kit_dir),
            check=True,
            capture_output=True,
        )
    subprocess.run(
        ["git", "add", "-A"], cwd=str(kit_dir), check=True, capture_output=True
    )
    proc = subprocess.run(
        ["git", "commit", "-m", f"Lock commission kit {instance_id or kit_dir.name}"],
        cwd=str(kit_dir),
        capture_output=True,
        text=True,
    )
    if proc.returncode not in (0, 1):
        raise RuntimeError(proc.stderr or proc.stdout or "git commit failed")
    return subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=str(kit_dir),
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def _api_request(
    method: str,
    url: str,
    *,
    token: str,
    body: dict[str, Any] | None = None,
) -> tuple[int, dict[str, Any] | list[Any] | None]:
    data = None
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "oaw-git-kit-issued",
    }
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read().decode("utf-8")
            parsed = json.loads(raw) if raw else None
            return resp.status, parsed
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw) if raw else None
        except json.JSONDecodeError:
            parsed = {"message": raw}
        return exc.code, parsed


def ensure_github_repo(*, owner: str, repo: str, token: str, private: bool = True) -> None:
    status, _ = _api_request(
        "GET", f"https://api.github.com/repos/{owner}/{repo}", token=token
    )
    if status == 200:
        return
    if status != 404:
        raise RuntimeError(f"GitHub GET repo failed HTTP {status}")

    # Try user repo create; if org, try org endpoint
    status, payload = _api_request(
        "POST",
        "https://api.github.com/user/repos",
        token=token,
        body={
            "name": repo,
            "private": private,
            "auto_init": False,
            "description": f"{instance_name()} issued-seat commission kit",
        },
    )
    if status in (201, 200):
        return
    # Org create fallback
    status2, payload2 = _api_request(
        "POST",
        f"https://api.github.com/orgs/{owner}/repos",
        token=token,
        body={
            "name": repo,
            "private": private,
            "auto_init": False,
            "description": f"{instance_name()} issued-seat commission kit",
        },
    )
    if status2 not in (201, 200):
        raise RuntimeError(
            f"GitHub create repo failed user={status} org={status2} "
            f"detail={payload or payload2}"
        )


def push_github(
    *,
    kit_dir: Path,
    repo_url: str,
    token: str,
    branch: str = "main",
) -> dict[str, Any]:
    owner, repo = parse_github_repo(repo_url)
    ensure_github_repo(owner=owner, repo=repo, token=token)
    # Push via remote URL that embeds token only in process argv env — do not write to .git/config permanently
    auth_url = f"https://x-access-token:{token}@github.com/{owner}/{repo}.git"
    # Remove any prior origin to avoid leaking URL into config long-term; use one-shot push URL
    subprocess.run(
        ["git", "remote", "remove", "origin"],
        cwd=str(kit_dir),
        capture_output=True,
    )
    subprocess.run(
        ["git", "remote", "add", "origin", f"https://github.com/{owner}/{repo}.git"],
        cwd=str(kit_dir),
        check=True,
        capture_output=True,
    )
    # Use credential via push URL without storing token in remote
    proc = subprocess.run(
        ["git", "push", "--force-with-lease", auth_url, f"HEAD:{branch}"],
        cwd=str(kit_dir),
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        # Redact token if it somehow appears
        err = (proc.stderr or proc.stdout or "git push failed").replace(token, "***")
        raise RuntimeError(err)
    sha = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=str(kit_dir),
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    return {
        "owner": owner,
        "repo": repo,
        "repoUrl": f"https://github.com/{owner}/{repo}",
        "resolvedCommit": sha,
        "branch": branch,
    }


def publish_kit(
    *,
    kit_dir: Path,
    content_hash: str,
    repo_url: str | None = None,
    local_git_commit: bool = False,
    publish_github: bool = False,
    execute_github: bool = False,
    github_branch: str = "main",
) -> dict[str, Any]:
    lock = _load_lock(kit_dir)
    lock["contentHash"] = content_hash
    lock["repoUrl"] = repo_url
    resolved_commit = None
    github_meta: dict[str, Any] | None = None

    need_commit = local_git_commit or (publish_github and execute_github)
    if need_commit:
        resolved_commit = _ensure_local_commit(kit_dir, lock.get("instanceId"))

    if publish_github:
        if not repo_url:
            raise ValueError("--publish-github requires --repo-url")
        if not execute_github:
            plan = github_publish_plan(repo_url=repo_url, kit_dir=kit_dir)
            lock["githubPublish"] = plan
            lock["notes"] = (
                "Commit-locked via contentHash. GitHub publish planned (dry-run); "
                "re-run with --execute and injected OAW_GITHUB_TOKEN/GITHUB_TOKEN."
            )
            _save_lock(kit_dir, lock)
            return lock
        token = resolve_github_token()
        if not token:
            raise RuntimeError(
                "GitHub publish requires injected token in "
                + " or ".join(TOKEN_ENV_CANDIDATES)
            )
        if not resolved_commit:
            resolved_commit = _ensure_local_commit(kit_dir, lock.get("instanceId"))
        # Re-hash after commit may change lock; refresh contentHash after push prep
        github_meta = push_github(
            kit_dir=kit_dir,
            repo_url=repo_url,
            token=token,
            branch=github_branch,
        )
        lock["repoUrl"] = github_meta["repoUrl"]
        resolved_commit = github_meta["resolvedCommit"]
        lock["githubPublish"] = {
            "mode": "github_push",
            "dryRun": False,
            "owner": github_meta["owner"],
            "repo": github_meta["repo"],
            "branch": github_meta["branch"],
            "tokenEnvUsed": next(
                n for n in TOKEN_ENV_CANDIDATES if os.environ.get(n, "").strip()
            ),
            # never record token value
        }

    lock["resolvedCommit"] = resolved_commit
    if not lock.get("notes"):
        lock["notes"] = "Commit-locked via contentHash"
    if resolved_commit:
        lock["notes"] = (
            f"Commit-locked via contentHash and git {resolved_commit}."
            + (
                " Pushed to GitHub with injected token."
                if github_meta
                else " Local commit only."
            )
        )
    _save_lock(kit_dir, lock)
    return lock
