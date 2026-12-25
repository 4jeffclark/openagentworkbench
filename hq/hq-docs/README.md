# hq-docs

Notes and conventions for HQ operations. Normative product docs land in `docs/` as spirals complete.

Operator cheat sheets and host reference-configs are **instance** material. They
live in the instance checkout (`OAW_INSTANCE_ROOT`) under `hq/hq-docs/`, not in
this OS tree.

| Path (in the instance) | Purpose |
|------|---------|
| `hq/hq-docs/cheatsheets/` | Sysadmin / ops cheat sheets for stack systems (OpenBao, LiteLLM, Ollama, OpenClaw, Hermes, Cursor, HQ ops, Foundry→Forge) |
| `hq/hq-docs/reference-configs/` | Secret-free host OS/service footprints (units, install pins, layouts). Not factory outputs or `hq/hq-tools/secrets/` twins. |
