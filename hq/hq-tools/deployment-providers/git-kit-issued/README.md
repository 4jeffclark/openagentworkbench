# git-kit-issued

Deployment provider for issued-seat commission kits.

- **Owns:** kit publish / content-hash lock / optional local git `resolvedCommit` / GitHub create+push with **injected** token.
- **Does not own:** runtime projection content (Cursor adapter) or claim-time secret values.
- **Token:** `OAW_GITHUB_TOKEN` or `GITHUB_TOKEN` from env / Actions secret / OpenBao inject — **never** committed.
- **Default:** `--publish-github` is a dry-run plan; `--execute` performs create/push.

```bash
# Plan only
python hq/hq-tools/deployment-providers/git-kit-issued/bin/publish-kit.py \
  --kit <kit-dir> --repo-url https://github.com/ORG/kit --publish-github

# Execute (token injected)
OAW_GITHUB_TOKEN=... python hq/hq-tools/deployment-providers/git-kit-issued/bin/publish-kit.py \
  --kit <kit-dir> --repo-url https://github.com/ORG/kit \
  --publish-github --execute
```

Instance CI (not this OS repo): `commission-kit-validate.yml` and `commission-kit-publish.yml` live in the instance checkout. OS CI is `.github/workflows/oaw-selfcheck.yml`.

Status: **mvp5_track_c** (MVP5.12 + injected-token GitHub publish).
