# Neutrality stress (adapter annex)

**Product definition:** [`docs/Open-Agent-Workbench-Product-Documentation.md`](../../../../docs/Open-Agent-Workbench-Product-Documentation.md) — Implementation → HQ → Hermes adapter.  
**Spiral evidence:** [`docs/Open-Agent-Workbench-Product-Roadmap.md`](../../../../docs/Open-Agent-Workbench-Product-Roadmap.md) §19 MVP4.4.

**Date:** 2026-07-23  
**Basis:** hq-host `materialize-all` of forged `baseline` onto runtime-01 (MVP4.3) without re-curating the forge.

## Question

Did bringing up a second runtime expose OpenClaw-shaped assumptions in cast, forge, or HQ bindings vocabulary?

## Diff results

| Surface | Finding | Action |
|---------|---------|--------|
| `foundry/ops/casts/oaw-employee-cast.json` | No OpenClaw file names, heartbeat, Control UI, or provider pins | None — leave as-is |
| `forge/ops/agents-forged/baseline/forged-agent.json` | Runtime-neutral `identity`/`context`/`intelligence`/`connectivity`; no `IDENTITY.md` / OpenClaw config | None — leave as-is |
| Forged `compatibility` may require `operator_web_ui` and/or `operator_cli` via `featureRequirements` | Hermes provides **CLI only** | **Honest adapter inventory** — do not claim web UI; use forge `anyOf` when either surface is enough |
| Historical forged token `operator_control_ui` | Split in MVP5 | Prefer `operator_web_ui` / `operator_cli` |
| HQ bindings | Runtime-specific blocks (`hermes` vs `openclaw`) are correct HQ knowledge, not forge pollution | None |
| LiteLLM model ids | Hermes strips `ollama/` / `kimi/` prefixes for custom endpoints | **Gateway accommodation** (aliases + `drop_params` on model-host) — not a forge change |
| `hermes claw migrate` | Attractive false path for “portability” | **Forbidden** on managed path; documented |

## Conclusion

**No forge/cast fix required for MVP4.** Neutrality held: same `baseline` forged definition materializes on OpenClaw and Hermes. Residual gaps are adapter/gateway degradations and operator surfaces, not semantic definition leakage.

## Follow-ups (non-blocking)

- Consider forged `featureRequirements` (`anyOf` / `allOf` / `exactlyOneOf`) when an archetype needs web UI, CLI, either, or exactly one.
- Keep LiteLLM alias policy as the accommodation layer for client model-id quirks.
