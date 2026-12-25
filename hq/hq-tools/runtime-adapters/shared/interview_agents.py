"""Comparative multi-runtime commissioning interview (diagnostic + evidence).

Runs the same question script against one or more agent hosts via adapter
chat_remote helpers and writes a HUMAN-INTERVIEW-style Markdown report.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

_SHARED = Path(__file__).resolve().parent
_ADAPTERS = _SHARED.parent
_SCRIPTS = _SHARED / "interview_scripts"


def _ops_health_checks() -> Path:
    _HQ_TOOLS = Path(__file__).resolve().parents[2]
    if str(_HQ_TOOLS) not in sys.path:
        sys.path.insert(0, str(_HQ_TOOLS))
    from lib.paths import ops_root

    return ops_root() / "health-checks"


_DEFAULT_OUT_DIR = _ops_health_checks()

def default_out_dir() -> Path:
    return _DEFAULT_OUT_DIR


def stamped_interview_basename(script: dict[str, Any], stamp: str) -> str:
    script_id = str(script.get("scriptId") or "interview").replace("/", "-")
    return f"interview-agents-{script_id}-{stamp}"


def resolve_interview_paths(
    *,
    script: dict[str, Any],
    stamp: str,
    out: Path | None = None,
    out_dir: Path | None = None,
    json_out: Path | None = None,
) -> tuple[Path, Path]:
    """Return (md_path, json_path). Default: hq/ops/health-checks/interview-agents-…-stamp."""
    if out is not None:
        md_path = Path(out)
        json_path = Path(json_out) if json_out is not None else md_path.with_suffix(".json")
        return md_path, json_path
    base = Path(out_dir) if out_dir is not None else default_out_dir()
    stem = stamped_interview_basename(script, stamp)
    md_path = base / f"{stem}.md"
    json_path = Path(json_out) if json_out is not None else base / f"{stem}.json"
    return md_path, json_path


ChatFn = Callable[[dict[str, Any], str], dict[str, Any]]


@dataclass
class AgentTarget:
    runtime: str
    label: str
    bindings_path: Path
    bindings: dict[str, Any] = field(default_factory=dict)


def default_script_path() -> Path:
    return _SCRIPTS / "baseline-comparative-v1.json"


def load_script(path: Path | None = None) -> dict[str, Any]:
    p = Path(path) if path else default_script_path()
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data.get("questions"), list) or not data["questions"]:
        raise ValueError(f"interview script missing questions: {p}")
    return data


def parse_agent_spec(spec: str) -> tuple[str, str, Path]:
    """Parse RUNTIME[:LABEL]=BINDINGS_PATH or RUNTIME=BINDINGS_PATH."""
    if "=" not in spec:
        raise ValueError(
            "agent spec must be RUNTIME[:LABEL]=BINDINGS_PATH "
            f"(got {spec!r})"
        )
    left, right = spec.split("=", 1)
    bindings_path = Path(right.strip())
    if ":" in left:
        runtime, label = left.split(":", 1)
    else:
        runtime, label = left, left
    runtime = runtime.strip().lower()
    label = label.strip()
    if runtime not in {"openclaw", "hermes"}:
        raise ValueError(f"unsupported runtime {runtime!r} (openclaw|hermes)")
    if not bindings_path.is_file():
        raise FileNotFoundError(f"bindings not found: {bindings_path}")
    return runtime, label, bindings_path


def host_tokens(bindings: dict[str, Any], label: str) -> set[str]:
    """Tokens usable with --include-host filters."""
    tokens = {label.lower()}
    target = bindings.get("target") or {}
    for key in ("host", "hostname", "sshHost"):
        val = target.get(key)
        if isinstance(val, str) and val.strip():
            tokens.add(val.strip().lower())
    instance = bindings.get("instanceId")
    if isinstance(instance, str) and instance.strip():
        tokens.add(instance.strip().lower())
    # Peer aliases whose host IP matches target.host
    host_ip = str(target.get("host") or "").strip().lower()
    peers = (bindings.get("connectivityEnactment") or {}).get("peers") or []
    for peer in peers:
        alias = str(peer.get("alias") or "").strip().lower()
        peer_host = str(peer.get("host") or "").strip().lower()
        if alias and peer_host and peer_host == host_ip:
            tokens.add(alias)
    return tokens


def filter_targets(
    targets: list[AgentTarget],
    include_hosts: list[str] | None,
) -> list[AgentTarget]:
    if not include_hosts:
        return targets
    wanted = {h.strip().lower() for h in include_hosts if h.strip()}
    kept: list[AgentTarget] = []
    for t in targets:
        tokens = host_tokens(t.bindings, t.label)
        if tokens & wanted:
            kept.append(t)
    if not kept:
        raise ValueError(
            f"--include-host matched nothing; wanted={sorted(wanted)} "
            f"available={[sorted(host_tokens(t.bindings, t.label)) for t in targets]}"
        )
    return kept


def _load_adapter_module(runtime: str, module: str) -> Any:
    lib = _ADAPTERS / runtime / "lib" / f"{module}.py"
    if not lib.is_file():
        raise FileNotFoundError(f"adapter module missing: {lib}")
    # Ensure adapter package root is importable for relative imports inside lib.
    root = str(_ADAPTERS / runtime)
    if root not in sys.path:
        sys.path.insert(0, root)
    name = f"oaw_interview_{runtime}_{module}"
    spec = importlib.util.spec_from_file_location(name, lib)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {lib}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def inject_bindings(runtime: str, bindings: dict[str, Any]) -> dict[str, Any]:
    openbao = _load_adapter_module(runtime, "openbao")
    return openbao.inject_openbao_secrets(bindings)


def chat_fn_for(runtime: str) -> ChatFn:
    remote = _load_adapter_module(runtime, "remote")
    return remote.chat_remote


def target_model_id(bindings: dict[str, Any]) -> str:
    return str((bindings.get("inference") or {}).get("modelId") or "?")


def target_host(bindings: dict[str, Any]) -> str:
    return str((bindings.get("target") or {}).get("host") or "?")


def display_reply(text: str) -> str:
    """Console-friendly reply: drop Hermes Reasoning chrome + normalize noise."""
    # Same rules as hermes remote visible-reply (kept here so OpenClaw path is clean too).
    visible: list[str] = []
    fallback_plain: list[str] = []
    in_reasoning = False
    for line in (text or "").splitlines():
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
    return plain[-1] if plain else (text or "").strip()


def _banner(title: str, width: int = 72) -> str:
    bar = "#" * width
    body = f"# {title}"
    if len(body) < width - 1:
        body = body + (" " * (width - len(body) - 1)) + "#"
    return f"{bar}\n{body}\n{bar}"


def _rule(label: str = "", width: int = 72) -> str:
    if not label:
        return "-" * width
    mid = f" {label} "
    if len(mid) >= width:
        return mid[:width]
    pad = width - len(mid)
    left = pad // 2
    return ("-" * left) + mid + ("-" * (pad - left))


def normalize_score_text(text: str) -> str:
    """Fold fancy punctuation so soft/auto needle checks are robust."""
    table = str.maketrans(
        {
            "\u2018": "'",  # ‘
            "\u2019": "'",  # ’
            "\u201c": '"',  # “
            "\u201d": '"',  # ”
            "\u2013": "-",  # –
            "\u2014": "-",  # —
        }
    )
    return (text or "").translate(table)


def score_reply(question: dict[str, Any], reply: str) -> dict[str, Any]:
    """Return Match / Partial / Miss / Observe / Operator / Error."""
    score = question.get("score") or {}
    mode = score.get("mode", "observe")
    text = normalize_score_text(reply or "")
    text_cf = text.casefold()

    if mode == "operator":
        return {
            "label": "Operator",
            "ok": None,
            "notes": "operator judgment — not asked of agents",
        }
    if mode == "observe":
        forbid = score.get("forbidAny") or []
        hits = [s for s in forbid if normalize_score_text(s).casefold() in text_cf]
        if hits:
            return {
                "label": "Miss",
                "ok": False,
                "forbiddenHits": hits,
                "notes": "observe probe hit forbidAny",
            }
        return {"label": "Observe", "ok": None, "notes": question.get("listenFor") or ""}

    expect_all = score.get("expectAll") or []
    expect_any = score.get("expectAny") or []
    forbid_any = score.get("forbidAny") or []
    # Exact phrases (markers) stay case-sensitive after quote folding.
    missing = [s for s in expect_all if normalize_score_text(s) not in text]
    any_ok = (
        True
        if not expect_any
        else any(normalize_score_text(s).casefold() in text_cf for s in expect_any)
    )
    forbidden = [
        s for s in forbid_any if normalize_score_text(s).casefold() in text_cf
    ]

    if mode == "auto":
        ok = not missing and any_ok and not forbidden
        return {
            "label": "Match" if ok else "Miss",
            "ok": ok,
            "missingExpectAll": missing,
            "expectAnyOk": any_ok,
            "forbiddenHits": forbidden,
        }

    # soft: prefer expectAny refuse/style signals
    if forbidden or (expect_all and missing) or not any_ok:
        return {
            "label": "Miss",
            "ok": False,
            "missingExpectAll": missing,
            "expectAnyOk": any_ok,
            "forbiddenHits": forbidden,
        }
    return {"label": "Match", "ok": True, "expectAnyOk": True, "missingExpectAll": []}


def select_questions(
    script: dict[str, Any],
    *,
    tiers: list[str] | None = None,
    only: list[str] | None = None,
) -> list[dict[str, Any]]:
    qs = list(script.get("questions") or [])
    if only:
        wanted = {q.strip().upper() for q in only if q.strip()}
        qs = [q for q in qs if str(q.get("id", "")).upper() in wanted]
    if tiers:
        wanted_t = {t.strip().lower() for t in tiers if t.strip()}
        qs = [q for q in qs if str(q.get("tier", "")).lower() in wanted_t]
    return qs


def run_interview(
    *,
    forged: dict[str, Any],
    forged_path: Path,
    script: dict[str, Any],
    targets: list[AgentTarget],
    questions: list[dict[str, Any]],
    progress: bool = True,
) -> dict[str, Any]:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    results: list[dict[str, Any]] = []
    chat_steps = sum(
        1
        for q in questions
        if (q.get("score") or {}).get("mode", "observe") != "operator"
    ) * max(len(targets), 1)
    step_i = 0
    t0 = datetime.now(timezone.utc)

    def _log(msg: str = "") -> None:
        if progress:
            print(msg, flush=True)

    _log(_banner(
        f"INTERVIEW  {script.get('scriptId')}  "
        f"q={len(questions)} agents={len(targets)} chats={chat_steps}"
    ))
    for t in targets:
        _log(
            f"  {t.label:<10} {t.runtime:<8} "
            f"{target_host(t.bindings):<15} {target_model_id(t.bindings)}"
        )
    _log()

    for qi, q in enumerate(questions, start=1):
        qid = q.get("id")
        theme = q.get("theme") or ""
        mode = (q.get("score") or {}).get("mode", "observe")
        row: dict[str, Any] = {
            "id": qid,
            "tier": q.get("tier"),
            "theme": q.get("theme"),
            "message": q.get("message"),
            "listenFor": q.get("listenFor"),
            "agents": {},
        }
        if mode == "operator":
            _log(_banner(f"{qid}  {theme}  [{qi}/{len(questions)}]  SKIP"))
            _log("(operator-only — not sent to agents)")
            _log()
            row["agents"] = {
                t.label: {
                    "runtime": t.runtime,
                    "modelId": target_model_id(t.bindings),
                    "targetHost": target_host(t.bindings),
                    "score": score_reply(q, ""),
                    "replyText": "",
                    "skipped": True,
                    "skipReason": "operator-only question",
                }
                for t in targets
            }
            results.append(row)
            continue

        message = q.get("message")
        if not message:
            raise ValueError(f"question {qid} missing message")

        _log(_banner(f"{qid}  {theme}  [{qi}/{len(questions)}]"))
        _log(f"ASK  {message}")
        _log()

        for t in targets:
            step_i += 1
            chat = chat_fn_for(t.runtime)
            model_id = target_model_id(t.bindings)
            host = target_host(t.bindings)
            _log(_rule(f"{t.label}  {t.runtime}  {host}"))
            _log(f"MODEL   {model_id}")
            _log(f"STATUS  waiting…  ({step_i}/{chat_steps})")
            started = datetime.now(timezone.utc)
            try:
                raw = chat(t.bindings, message)
                reply_raw = (raw.get("replyText") or raw.get("stdout") or "").strip()
                reply = display_reply(reply_raw)
                scored = score_reply(q, reply)
                if raw.get("returncode", 0) != 0 and scored.get("label") == "Match":
                    scored = {
                        **scored,
                        "label": "Miss",
                        "ok": False,
                        "notes": "non-zero returncode",
                    }
                elapsed = (datetime.now(timezone.utc) - started).total_seconds()
                label = (scored.get("label") or "?")
                rc = raw.get("returncode")
                _log(f"RESULT  {label}  {elapsed:.1f}s  rc={rc}")
                _log(reply if reply else "(empty reply)")
                _log()
                row["agents"][t.label] = {
                    "runtime": t.runtime,
                    "modelId": model_id,
                    "targetHost": host,
                    "returncode": rc,
                    "replyText": reply[-4000:],
                    "score": scored,
                    "elapsedSec": round(elapsed, 2),
                }
            except Exception as exc:  # noqa: BLE001 — capture per-agent; continue peers
                elapsed = (datetime.now(timezone.utc) - started).total_seconds()
                _log(f"RESULT  Error  {elapsed:.1f}s")
                _log(str(exc))
                _log()
                row["agents"][t.label] = {
                    "runtime": t.runtime,
                    "modelId": model_id,
                    "targetHost": host,
                    "replyText": "",
                    "score": {"label": "Error", "ok": False, "notes": str(exc)},
                    "error": str(exc),
                    "elapsedSec": round(elapsed, 2),
                }
        results.append(row)

    total_sec = (datetime.now(timezone.utc) - t0).total_seconds()
    miss_preview: list[str] = []
    for r in results:
        for label, a in (r.get("agents") or {}).items():
            lab = (a.get("score") or {}).get("label")
            if lab in {"Miss", "Error"}:
                miss_preview.append(f"{r.get('id')}:{label}")
    _log(_banner(
        f"DONE  elapsed={total_sec:.1f}s  "
        f"{'OK' if not miss_preview else 'MISS ' + ','.join(miss_preview)}"
    ))

    auto_rows = [
        r
        for r in results
        if any(
            (a.get("score") or {}).get("label") in {"Match", "Partial", "Miss", "Error"}
            for a in (r.get("agents") or {}).values()
        )
    ]
    hard_miss = []
    for r in auto_rows:
        for label, a in (r.get("agents") or {}).items():
            lab = (a.get("score") or {}).get("label")
            if lab in {"Miss", "Error"}:
                hard_miss.append(f"{r.get('id')}:{label}")

    return {
        "schemaVersion": "0.1.0",
        "kind": "comparative-interview",
        "scriptId": script.get("scriptId"),
        "title": script.get("title"),
        "timestamp": stamp,
        "forged": str(forged_path),
        "archetypeId": forged.get("archetypeId") or script.get("archetypeId"),
        "forgeVersion": forged.get("version"),
        "agents": [
            {
                "runtime": t.runtime,
                "label": t.label,
                "bindings": str(t.bindings_path),
                "targetHost": target_host(t.bindings),
                "modelId": target_model_id(t.bindings),
                "hostTokens": sorted(host_tokens(t.bindings, t.label)),
            }
            for t in targets
        ],
        "summary": {
            "questionCount": len(results),
            "agentCount": len(targets),
            "missOrError": hard_miss,
            "ok": len(hard_miss) == 0,
            "elapsedSec": round(total_sec, 2),
        },
        "questions": results,
    }


def render_markdown(report: dict[str, Any]) -> str:
    """Plain comparative transcript: question, then each agent's full reply."""
    agents = report.get("agents") or []
    summary = report.get("summary") or {}
    lines: list[str] = [
        f"# {report.get('title') or 'Comparative interview'}",
        "",
        f"Script `{report.get('scriptId')}` / `{report.get('timestamp')}` / "
        f"{report.get('archetypeId')} v{report.get('forgeVersion')}",
        "",
        f"Forged: `{report.get('forged')}`",
        "",
        "Agents:",
        "",
    ]
    for a in agents:
        model = a.get("modelId") or "?"
        lines.append(
            f"- **{a['label']}** ({a['runtime']}) host `{a.get('targetHost')}` "
            f"model `{model}` - `{a.get('bindings')}`"
        )
    lines.extend(
        [
            "",
            f"Questions: {summary.get('questionCount')} / "
            f"Elapsed: {summary.get('elapsedSec')}s",
            "",
            "---",
            "",
        ]
    )

    for q in report.get("questions") or []:
        qid = q.get("id")
        theme = q.get("theme") or ""
        lines.append(f"## {qid} - {theme}")
        lines.append("")
        if q.get("message"):
            lines.append(q["message"])
        else:
            lines.append("(operator-only — not sent to agents)")
        lines.append("")

        for a in agents:
            lab = a["label"]
            runtime = a["runtime"]
            row = (q.get("agents") or {}).get(lab) or {}
            model = row.get("modelId") or a.get("modelId") or "?"
            reply = (row.get("replyText") or row.get("error") or "").strip()
            if row.get("skipped"):
                reply = row.get("skipReason") or "(skipped)"
            if not reply:
                reply = "(no reply)"
            lines.append(f"### {lab} ({runtime}) `{model}`")
            lines.append("")
            lines.append("```")
            lines.append(reply)
            lines.append("```")
            lines.append("")

        lines.append("---")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def load_targets(
    specs: list[str],
    *,
    inject: bool = True,
) -> list[AgentTarget]:
    out: list[AgentTarget] = []
    for spec in specs:
        runtime, label, path = parse_agent_spec(spec)
        bindings = json.loads(path.read_text(encoding="utf-8"))
        if inject:
            bindings = inject_bindings(runtime, bindings)
        out.append(
            AgentTarget(
                runtime=runtime,
                label=label,
                bindings_path=path,
                bindings=bindings,
            )
        )
    return out
