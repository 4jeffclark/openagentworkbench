# Hermes semantic map (adapter annex)

**Product definition:** [`docs/Open-Agent-Workbench-Product-Documentation.md`](../../../../docs/Open-Agent-Workbench-Product-Documentation.md) — Implementation → HQ → Hermes adapter.

Maps runtime-neutral **Forged Agent Definition** fields to Hermes artifacts.

## Composition rules (baseline thin smoke)

| Forged field | Hermes artifact | Rule |
|--------------|-----------------|------|
| `identity.displayName` | `SOUL.md` H1 | Title line |
| `identity.role` | `SOUL.md` | `**Role:** …` |
| `identity.summary` | `SOUL.md` | Prose block after role |
| `context.style` | `SOUL.md` | `## Interaction style` |
| `context.principles[]` | `SOUL.md` + mirrored bullets in `AGENTS.md` | Principles are identity-level; ops file repeats for session clarity |
| `context.smokeMarker` | `SOUL.md` (`**Smoke marker (exact):**`) and `AGENTS.md` verbatim block | Must exist before first chat |
| `intelligence` | Not a file | HQ `bindings.inference` → `hermes config set model.*` |
| `connectivity[]` | Not a Hermes file | HQ OpenBao SSH enactment on host |
| `compatibility.minRuntimeFeatures` | Adapter gate | Profile documents degrade/reject |
| `instanceState.*` | Future stubs | Hermes→Hermes only (MVP4.6 / R4) |

## Explicit non-mappings

| OpenClaw / other | Hermes |
|------------------|--------|
| `IDENTITY.md` | **Not used** — folded into `SOUL.md` |
| `HEARTBEAT.md` / heartbeat.every | No file; degrade matrix in MVP4.5 |
| Control UI / device approve / Caddy | Degraded to CLI/`doctor` |
| `hermes claw migrate` from OpenClaw | **Forbidden** as OAW commission proof |

## Ordering constraint

1. `hermes profile create` may seed a default `SOUL.md`.
2. Adapter **must overwrite** `SOUL.md` (and seed `AGENTS.md`) from staging **before** first `chat -q`.
3. Hermes never overwrites an existing `SOUL.md` on its own — the adapter owns the write.

## Implementation

Rendered by `lib/render.py` (`_soul_md`, `_agents_md`) into staging:

```text
staging/
  workspace/SOUL.md
  workspace/AGENTS.md
  cli-plan.json
  render-meta.json
```
