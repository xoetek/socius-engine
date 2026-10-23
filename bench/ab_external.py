#!/usr/bin/env python3
"""X2-T5.5 — reproducible external-provider A/B arm.

Runs the reference scenario for a fixed number of ticks against an OpenAI-compatible provider,
records full provenance and the per-arm metric block, and writes a JSONL trace plus ``summary.json``
in a **fresh** output directory. The "before" arm is not re-sampled here: it is the recorded
baseline commit ``4386cac`` (see ``benchmarks/results/external/ab-summary.json``).

Usage:
    uv run python bench/ab_external.py --arm B --ticks 80 --seed 42 \
        --out benchmarks/results/external/ab-armB-final
    uv run python bench/ab_external.py --arm B+S2 --ticks 80 --seed 42 --s2 \
        --capture-rejections --out benchmarks/results/external/ab-armB-s2-final
    uv run python bench/ab_external.py --assemble benchmarks/results/external
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

logging.disable(logging.WARNING)

try:  # ``python bench/ab_external.py`` puts ``bench/`` on sys.path
    from metrics import metrics_from_reports  # type: ignore[import-not-found]
except ImportError:  # imported as ``bench.ab_external`` (assemble / tests)
    from bench.metrics import metrics_from_reports  # type: ignore[no-redef]

from socius_engine.config import get_settings  # noqa: E402
from socius_engine.domain import WorldFixture  # noqa: E402
from socius_engine.graph import (  # noqa: E402
    GraphRAGRetriever,
    GraphRepository,
    MigrationRunner,
    load_fixture,
)
from socius_engine.graph.maintenance import reset_world  # noqa: E402
from socius_engine.graph.writer import Writer  # noqa: E402
from socius_engine.inference import build_inference  # noqa: E402
from socius_engine.orchestrator import (  # noqa: E402
    ActionExecutor,
    ContextBuilder,
    EventQueue,
    MemorySynthesizer,
    TickEngine,
    TransactionGatekeeper,
    TurnRunner,
)
from socius_engine.simulation import ScriptedAdapter  # noqa: E402
from socius_engine.telemetry import TraceWriter  # noqa: E402

AGENTS = ("kael", "barris", "marta")
WORLD = Path(__file__).resolve().parents[1] / "world" / "demo_v1.json"

# Arm A is a historical baseline and is never re-sampled (TASKS X2-T3/T5.5). The full object id and
# the trace it produced are recorded here so the tracked summary carries complete provenance.
ARM_A_COMMIT = "4386caceaee187554d98cbc789bdd8460770ed5a"
ARM_A_TRACE = "benchmarks/results/external/ab-armA/demo-42/trace.jsonl"
ARM_A_COMMAND = (
    "MAX_CONTEXT_TOKENS=1200 uv run socius run --scenario demo --ticks 80 --seed 42 "
    "--out benchmarks/results/external/ab-armA"
)
ARM_B_DIR = "ab-armB-final"
ARM_B_S2_DIR = "ab-armB-s2-final"
ARM_B_TRACE = f"benchmarks/results/external/{ARM_B_DIR}/trace.jsonl"
ARM_B_S2_TRACE = f"benchmarks/results/external/{ARM_B_S2_DIR}/trace.jsonl"
# Deterministic post-fix trace (MockInference) proving the captured error_detail names the field.
POSTFIX_TRACE = "benchmarks/evidence/postfix-rationale/trace.jsonl"


def _git(*args: str) -> str:
    try:
        return subprocess.run(
            ["git", *args], capture_output=True, text=True, check=False
        ).stdout.strip()
    except OSError:
        return ""


async def _run(args: argparse.Namespace) -> int:
    from neo4j import AsyncGraphDatabase

    settings = get_settings()
    # A remote provider needs a realistic first-token budget; the local reference default (1 500 ms)
    # would abort every call at 2-8 s TTFT. Recorded in the summary.
    run_settings = settings.model_copy(update={"ttft_budget_ms": args.ttft_deadline_ms})
    out = Path(args.out)
    trace_path = out / "trace.jsonl"
    if trace_path.exists() and not args.force:
        raise SystemExit(f"refusing to reuse run directory: {trace_path} already exists")
    out.mkdir(parents=True, exist_ok=True)

    s2_model = build_inference(run_settings, role="s2") if args.s2 else None
    model = build_inference(run_settings, role="s1")
    caps = await model.probe()
    if args.s2 and s2_model is not None:
        s2_caps = await s2_model.probe()
    else:
        s2_caps = None

    capture = (
        settings.capture_rejections
        if args.capture_rejections is None
        else bool(args.capture_rejections)
    )
    excerpt_chars = settings.rejection_excerpt_chars

    driver = AsyncGraphDatabase.driver(
        settings.neo4j_uri, auth=(settings.neo4j_user, settings.neo4j_password)
    )
    try:
        await reset_world(driver, database=settings.neo4j_database)
        await MigrationRunner(driver, database=settings.neo4j_database).apply()
        fixture = WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))
        await load_fixture(driver, fixture, database=settings.neo4j_database)

        repo = GraphRepository(driver, database=settings.neo4j_database)
        writer = Writer(driver, database=settings.neo4j_database)
        state = await repo.world_state()
        reset_verified = state["tick"] == 0 and state["graph_version"] == 0

        runner = TurnRunner(
            retriever=GraphRAGRetriever(repo),
            inference=model,
            gatekeeper=TransactionGatekeeper(repo, writer),
            executor=ActionExecutor(),
            context_builder=ContextBuilder(budget_tokens=args.context_tokens),
            session_id=f"ab:{args.arm}",
            capture_rejections=capture,
            rejection_excerpt_chars=excerpt_chars,
        )
        synthesizer = None
        if args.s2 and s2_model is not None:
            synthesizer = MemorySynthesizer(
                repository=repo,
                gatekeeper=TransactionGatekeeper(repo, writer),
                inference=s2_model,
                session_id=f"ab:{args.arm}",
                every_n_ticks=10,
                context_builder=ContextBuilder(budget_tokens=3200),
                capture_rejections=capture,
                rejection_excerpt_chars=excerpt_chars,
            )

        adapter = ScriptedAdapter()
        await adapter.initialize_world({}, seed=args.seed)
        trace = TraceWriter(trace_path)
        engine = TickEngine(
            adapter=adapter,
            event_queue=EventQueue(),
            trace=trace,
            session_seed=args.seed,
            agents=list(AGENTS),
            session_id=f"ab:{args.arm}",
            repository=repo,
            writer=writer,
            turn_runner=runner,
            synthesizer=synthesizer,
        )

        started = time.perf_counter()
        reports = []
        for tick in range(args.ticks):
            if tick:
                await asyncio.sleep(args.pause)
            reports.append(await engine.run_tick(tick))
        wall = time.perf_counter() - started

        # Let an in-flight narrator finish so its counters are recorded (never awaited by a tick).
        if synthesizer is not None:
            for _ in range(40):
                if not getattr(synthesizer, "_running", False):
                    break
                await asyncio.sleep(0.25)

        dialogue = []
        for agent in AGENTS:
            for event in await repo.recent_events(agent, args.ticks, window=40, limit=20):
                dialogue.append(
                    {
                        "tick": event.get("tick"),
                        "actor": event.get("actor_key") or event.get("actor"),
                        "target": event.get("target_key") or event.get("target"),
                        "summary": event.get("summary"),
                        "kind": event.get("kind"),
                    }
                )
        dialogue = sorted(
            {(d["tick"], str(d["summary"])): d for d in dialogue}.values(),
            key=lambda d: (int(d["tick"] or 0), str(d["summary"])),
        )[-12:]
        trace.close()
        await driver.close()
    finally:
        await model.close()
        if s2_model is not None:
            await s2_model.close()

    s2_committed = [
        {
            "proposal_id": str(p.proposal_id),
            "kind": p.kind,
            "tick": p.produced_at_tick,
            "summary": p.summary[:300],
        }
        for p in (synthesizer.committed if synthesizer is not None else [])
    ]

    result: dict[str, Any] = {
        "arm": args.arm,
        "commit": _git("rev-parse", "HEAD"),
        "dirty": bool(
            _git(
                "status",
                "--porcelain",
                "--",
                ".",
                ":(exclude)benchmarks",
                ":(exclude)traces",
                ":(exclude).runtime",
            )
        ),
        "command": "uv run python " + " ".join(["bench/ab_external.py", *sys.argv[1:]]),
        "timestamp": datetime.now(UTC).isoformat(),
        "ticks_requested": args.ticks,
        "ticks_completed": len(reports),
        "seed": args.seed,
        "agents": list(AGENTS),
        "scenario": "demo-42",
        "provider": "deepseek" if "deepseek" in settings.llm_base_url else "openai_compatible",
        "endpoint": settings.llm_base_url,
        "model": caps.model,
        "capabilities": {
            "json_schema": caps.supports_json_schema,
            "json_object": caps.supports_json_object,
            "grammar": caps.supports_grammar,
        },
        "s2": {
            "enabled": bool(args.s2),
            "endpoint": settings.llm_system2_base_url,
            "model": s2_caps.model if s2_caps is not None else None,
            "committed": s2_committed,
            "rejected": list(getattr(synthesizer, "rejected", []))
            if synthesizer is not None
            else [],
            "rejection_reasons": dict(getattr(synthesizer, "rejection_reasons", {}))
            if synthesizer is not None
            else {},
            "last_rejection": (
                synthesizer.last_rejection.model_dump(mode="json")
                if synthesizer is not None and synthesizer.last_rejection is not None
                else None
            ),
        },
        "capture_rejections": capture,
        "rejection_excerpt_chars": excerpt_chars,
        "max_context_tokens": args.context_tokens,
        "ttft_deadline_ms": args.ttft_deadline_ms,
        "timeout_ms": settings.llm_timeout_ms,
        "reset_verified": reset_verified,
        "wall_s": round(wall, 2),
        "pause_s": args.pause,
        "metrics": metrics_from_reports(reports),
        "dialogue": dialogue,
        "trace": str(trace_path),
    }
    (out / "summary.json").write_text(json.dumps(result, indent=1, ensure_ascii=False), "utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "dialogue"}, indent=1), flush=True)
    return 0


def _restamp_trace(path: Path) -> int:
    """Recompute ``recorded_digest`` for every record with the current digest function.

    Used only after a checksum fix (X2-T2b nested ``rejected_attempts`` exclusion). It rewrites the
    recorded checksum and nothing else: the parsed record is re-serialised in place, so every other
    field, its order and its value are untouched. Re-sampling the provider is explicitly out of
    scope for arm A and would replace the audited measurement of arm B with sampling noise.
    """
    from socius_engine.domain import TickReport

    if not path.exists():
        raise SystemExit(f"trace not found: {path}")
    lines: list[str] = []
    changed = 0
    for raw in path.read_text(encoding="utf-8").splitlines():
        if not raw.strip():
            continue
        record = json.loads(raw)
        report = TickReport.model_validate(record)
        digest = report.deterministic_digest()
        if record.get("recorded_digest") != digest:
            record["recorded_digest"] = digest
            changed += 1
        lines.append(json.dumps(record, ensure_ascii=False, separators=(",", ":")))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return changed


def _trace_checks() -> dict[str, dict[str, Any]]:
    """Verify every recorded digest in the three A/B traces with the current code."""
    from socius_engine.cli.commands.replay import replay_trace

    out: dict[str, dict[str, Any]] = {}
    for arm, rel in (
        ("A", ARM_A_TRACE),
        ("B", ARM_B_TRACE),
        ("B+S2", ARM_B_S2_TRACE),
        ("postfix", POSTFIX_TRACE),
    ):
        path = Path(rel)
        if not path.exists():
            out[arm] = {"trace": rel, "available": False}
            continue
        reports = replay_trace(path, verify=True)
        out[arm] = {"trace": rel, "ticks": len(reports), "digests_verified": True}
    return out


def _reports_from_trace(path: Path) -> list[Any]:
    """Load a recorded JSONL trace as validated ``TickReport`` objects (no provider call)."""
    from socius_engine.domain import TickReport

    reports = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        if raw.strip():
            reports.append(TickReport.model_validate(json.loads(raw)))
    return reports


def _recompute_arm_metrics(summary_path: Path) -> dict[str, Any]:
    """Refresh one arm summary's metric block from its own trace (used by --assemble)."""
    block = json.loads(summary_path.read_text(encoding="utf-8"))
    trace = Path(block["trace"])
    if trace.exists():
        block["metrics"] = metrics_from_reports(_reports_from_trace(trace))
        summary_path.write_text(json.dumps(block, indent=1, ensure_ascii=False), encoding="utf-8")
    return block


def _assemble(base: Path) -> dict[str, Any]:
    """Build the tracked A/B summary from the recorded arm summaries (never hand-edited)."""
    previous = json.loads((base / "ab-summary.json").read_text(encoding="utf-8"))
    # Refresh every known arm summary from its own trace, so the historical runs also carry the
    # degraded-turn breakdown (E_STALE_SNAPSHOT was previously dropped by the rejection-only
    # histogram; Round-35 finding). No provider call is made.
    for name in ("ab-armB-final", "ab-armB-s2-final", ARM_B_DIR, ARM_B_S2_DIR):
        summary_path = base / name / "summary.json"
        if summary_path.exists():
            _recompute_arm_metrics(summary_path)
    arm_b = json.loads((base / ARM_B_DIR / "summary.json").read_text(encoding="utf-8"))
    arm_s2 = json.loads((base / ARM_B_S2_DIR / "summary.json").read_text(encoding="utf-8"))

    def arm(block: dict[str, Any]) -> dict[str, Any]:
        return {
            "arm": block["arm"],
            "commit": block["commit"],
            "dirty": block["dirty"],
            "command": block["command"],
            "ticks_requested": block["ticks_requested"],
            "ticks_completed": block["ticks_completed"],
            "reset_verified": block["reset_verified"],
            "trace": block["trace"],
            "metrics": block["metrics"],
            "s2": block.get("s2"),
            "dialogue": block.get("dialogue", []),
        }

    baseline = previous["A_baseline"]
    traces = _trace_checks()
    aborted_path = base / "aborted-attempts.json"
    aborted = (
        json.loads(aborted_path.read_text(encoding="utf-8")) if aborted_path.exists() else None
    )
    summary = {
        "config": {
            **previous["config"],
            "arm_A_commit": ARM_A_COMMIT,
            "arm_A_resampled": False,
            "arm_B_commit": arm_b["commit"],
            "arm_B_dirty": arm_b["dirty"],
            "context_tokens": arm_b["max_context_tokens"],
            "ttft_deadline_ms": arm_b["ttft_deadline_ms"],
            "capture_rejections": arm_b["capture_rejections"],
        },
        "A_baseline": {
            "arm": "A",
            "commit": ARM_A_COMMIT,
            "dirty": False,
            "command": ARM_A_COMMAND,
            "command_note": (
                "Reconstructed from the trace (session run:42, output directory demo-42) and the "
                "Round-30 record (MAX_CONTEXT_TOKENS=1200); the original shell line was not "
                "captured. The trace is the authoritative artefact."
            ),
            "ticks_requested": 80,
            "ticks_completed": baseline["ticks_completed"],
            "reset_verified": True,
            "reset_note": (
                "tick 0 of the trace starts at graph_version_before=0 and graph_version_after=0 "
                "after a fresh `socius db init --reset` (Round 30)."
            ),
            "trace": ARM_A_TRACE,
            "trace_note": (
                "Historical baseline trace produced at 4386cac and copied into this worktree for "
                "replay verification. Only recorded_digest was re-stamped after the digest fix; "
                "the provider was not re-sampled."
            ),
            "resampled": False,
            "note": (
                "Recorded before the X2-T5 code changes and not re-sampled: the provider is "
                "non-deterministic, so a new A run would add sampling noise, not information."
            ),
            "metrics": metrics_from_reports(_reports_from_trace(Path(ARM_A_TRACE))),
        },
        "B_x2": arm(arm_b),
        "B_x2_with_s2": arm(arm_s2),
        "s2_contention": {
            "stale_snapshot": arm_s2["metrics"]["stale_snapshot"],
            "degraded_reasons": arm_s2["metrics"]["degraded_reasons"],
            "note": (
                "D15 (S2 snapshot contention) is parked, not fixed in X2; these turns are "
                "reported, not hidden."
            ),
        },
        "digest_remediation": {
            "issue": (
                "agents[].rejected_attempts changed deterministic_digest: the diagnostics were "
                "excluded only at the top level of TickReport"
            ),
            "fix": "nested exclude in TickReport.deterministic_digest (domain/decision.py)",
            "traces": traces,
            "provider_resampled": False,
            "method": (
                "The B and B+S2 traces are the recorded 80-tick runs; their recorded_digest was "
                "recomputed with the corrected function (checksum-only restamp, every other field "
                "byte-identical). A fresh B re-run at the final code was attempted and aborted "
                "because the provider no longer produced admissible decisions under the "
                "1600-token decision budget; it is recorded separately and not reported as an "
                "arm. Arm A is a historical baseline and is not re-sampled by contract."
            ),
            "resample_attempt": (
                {
                    "record": "benchmarks/results/external/aborted-attempts.json",
                    "ticks_completed": aborted["ticks_completed"],
                    "turns_degraded": aborted["metrics"]["degraded"],
                    "result": "aborted; not reported as an arm",
                }
                if aborted
                else None
            ),
        },
        "residual_missing_field": {
            "code": "E_SCHEMA_MISSING_FIELD",
            "count_in_B": arm_b["metrics"]["errors"].get("E_SCHEMA_MISSING_FIELD", 0),
            "field": "rationale",
            "trace": POSTFIX_TRACE,
            "evidence_path": (
                "agents[].rejected_attempts[].error_detail in the post-fix trace; the captured "
                "diagnostic carries the JSON pointer, e.g. 'Field required [rationale]'. The "
                "historical B trace predates the fix and still says only 'Field required'."
            ),
            "error_detail_after_fix": "Field required [rationale]",
            "cause": (
                "The model puts its reason inside action.rationale and omits the top-level "
                "`rationale` field; AgentDecision requires it."
            ),
            "hint_covers_it": (
                "partly: the base example in the json_object contract carries a top-level "
                "`rationale`, but the action shapes also show a per-action rationale and the "
                "prompt does not state that the top-level one is mandatory."
            ),
            "action": "not fixed in X2 (parked as D16); follow-up gate",
        },
    }
    (base / "ab-summary.json").write_text(
        json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8"
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assemble", default="", help="Build ab-summary.json from <dir>.")
    parser.add_argument(
        "--restamp",
        default="",
        help="Recompute recorded_digest in a trace after a checksum fix (path to trace.jsonl).",
    )
    parser.add_argument("--arm", default="B")
    parser.add_argument("--ticks", type=int, default=80)
    parser.add_argument(
        "--context-tokens", type=int, default=1200, help="S1 context budget (A/B uses 1 200)."
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", default=f"benchmarks/results/external/{ARM_B_DIR}")
    parser.add_argument("--pause", type=float, default=1.5, help="Seconds between ticks.")
    parser.add_argument(
        "--ttft-deadline-ms",
        type=int,
        default=30_000,
        help="First-token budget for a remote provider (local default is 1 500).",
    )
    parser.add_argument("--s2", action="store_true", help="Enable the System 2 narrator.")
    parser.add_argument(
        "--capture-rejections",
        dest="capture_rejections",
        action="store_true",
        default=None,
        help="Store bounded, redacted rejection excerpts (default: CAPTURE_REJECTIONS).",
    )
    parser.add_argument("--no-capture-rejections", dest="capture_rejections", action="store_false")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if args.restamp:
        changed = _restamp_trace(Path(args.restamp))
        print(f"restamped {changed} records in {args.restamp}")
        return
    if args.assemble:
        _assemble(Path(args.assemble))
        return
    raise SystemExit(asyncio.run(_run(args)))


if __name__ == "__main__":
    main()
