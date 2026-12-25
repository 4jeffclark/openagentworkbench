#!/usr/bin/env python3
"""git-kit-issued: publish / commit-lock a staged commission kit (MVP5.12).

Token for GitHub push is injected via env (OAW_GITHUB_TOKEN, OAW_GITHUB_TOKEN, or
GITHUB_TOKEN) — never from files in the repo.

Examples:

  # Local lock only
  python hq/hq-tools/deployment-providers/git-kit-issued/bin/publish-kit.py \\
    --kit <kit-dir> --local-git-commit

  # Plan GitHub publish (no push)
  python hq/hq-tools/deployment-providers/git-kit-issued/bin/publish-kit.py \\
    --kit <kit-dir> --repo-url https://github.com/ORG/kit-repo --publish-github

  # Execute GitHub publish (requires injected token)
  OAW_GITHUB_TOKEN=... python hq/hq-tools/deployment-providers/git-kit-issued/bin/publish-kit.py \\
    --kit <kit-dir> --repo-url https://github.com/ORG/kit-repo \\
    --publish-github --execute
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_HQ_TOOLS = Path(__file__).resolve().parents[3]
if str(_HQ_TOOLS) not in sys.path:
    sys.path.insert(0, str(_HQ_TOOLS))
from lib.paths import hq_tools_root  # noqa: E402

_LIB = Path(__file__).resolve().parents[1] / "lib"
_CURSOR_LIB = hq_tools_root() / "runtime-adapters" / "cursor" / "lib"
for p in (_LIB, _CURSOR_LIB):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import publish as pub  # noqa: E402
import render as kit_render  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Publish commit-locked commission kit")
    p.add_argument("--kit", required=True)
    p.add_argument("--repo-url", help="GitHub URL for claim distribution")
    p.add_argument(
        "--local-git-commit",
        action="store_true",
        help="Create a local git commit in the kit dir for a real resolvedCommit SHA",
    )
    p.add_argument(
        "--publish-github",
        action="store_true",
        help="Plan or execute GitHub create/push (token from env)",
    )
    p.add_argument(
        "--execute",
        action="store_true",
        help="With --publish-github: actually push (default is dry-run plan)",
    )
    p.add_argument("--github-branch", default="main")
    args = p.parse_args(argv)
    kit = Path(args.kit)
    if not (kit / "lock.json").is_file():
        print("error: kit missing lock.json", file=sys.stderr)
        return 2
    content_hash = kit_render.sha256_tree(kit)
    try:
        lock = pub.publish_kit(
            kit_dir=kit,
            content_hash=content_hash,
            repo_url=args.repo_url,
            local_git_commit=args.local_git_commit,
            publish_github=args.publish_github,
            execute_github=args.execute,
            github_branch=args.github_branch,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(lock, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
