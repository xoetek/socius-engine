#!/usr/bin/env python3
"""X2-T5.5 — reproducible external-provider A/B arm.

Runs the reference scenario for a fixed number of ticks against an OpenAI-compatible provider,
records full provenance and the per-arm metric block, and writes a JSONL trace plus ``summary.json``
in a **fresh** output directory. The "before" arm is not re-sampled here: it is the recorded
baseline commit ``4386cac`` (see ``benchmarks/results/external/ab-summary.json``).

Usage:
    uv run python benchmarks/harness/ab_external.py --arm B_d21 --ticks 80 --seed 42 \
        --capture-rejections --out benchmarks/results/external/ab-armB-d21
    uv run python benchmarks/harness/ab_external.py --arm B+S2 --ticks 80 --seed 42 --s2 \
        --capture-rejections --out benchmarks/results/external/ab-armB-s2-d20
    uv run python benchmarks/harness/ab_external.py --assemble benchmarks/results/external

The bare-run ``--out`` default is the current gate's arm (``ab-armB-d21``), so an unqualified run
can never overwrite a historical arm directory. The X2 arms (``ab-armB-final`` /
``ab-armB-s2-final``), the D16 arms (``ab-armB-d16`` / ``ab-armB-s2-d16``) and the D20 arms
(``ab-armB-d20`` / ``ab-armB-s2-d20``) stay tracked; ``--assemble`` reads their summaries read-only
and never rewrites them (D16-T4).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

try:  # ``python benchmarks/harness/ab_external.py`` puts ``benchmarks/harness/`` on sys.path
    from metrics import (  # type: ignore[import-not-found]
        DEMO_INTENDED_FACT,
        DEMO_INTENDED_TASK,
        metrics_from_reports,
        scenario_effects,
    )
    from prompt_capture import PromptCapture  # type: ignore[import-not-found]
except ImportError:  # imported as ``bench.ab_external`` (assemble / tests)
    from benchmarks.harness.metrics import (  # type: ignore[no-redef]
        DEMO_INTENDED_FACT,
        DEMO_INTENDED_TASK,
        metrics_from_reports,
        scenario_effects,
    )
    from benchmarks.harness.prompt_capture import PromptCapture  # type: ignore[no-redef]

from socius_engine.config import get_settings
from socius_engine.domain import WorldFixture
from socius_engine.graph import (
    GraphRAGRetriever,
    GraphRepository,
    MigrationRunner,
    create_async_driver,
    load_fixture,
)
from socius_engine.graph.maintenance import reset_world
from socius_engine.graph.writer import Writer
from socius_engine.inference import build_inference
from socius_engine.orchestrator import (
    ActionExecutor,
    ContextBuilder,
    EventQueue,
    MemorySynthesizer,
    TickEngine,
    TransactionGatekeeper,
    TurnRunner,
)
from socius_engine.orchestrator.turn import MAX_DECISION_TOKENS
from socius_engine.simulation import ScriptedAdapter
from socius_engine.telemetry import TraceWriter

AGENTS = ("kael", "barris", "marta")
WORLD = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"

# Arm A is a historical baseline and is never re-sampled (TASKS X2-T3/T5.5). The full object id and
# the trace it produced are recorded here so the tracked summary carries complete provenance.
ARM_A_COMMIT = "4386caceaee187554d98cbc789bdd8460770ed5a"
ARM_A_TRACE = "benchmarks/results/external/ab-armA/demo-42/trace.jsonl"
ARM_A_COMMAND = (
    "MAX_CONTEXT_TOKENS=1200 uv run socius run --scenario demo --ticks 80 --seed 42 "
    "--out benchmarks/results/external/ab-armA"
)
# D16-T4: fresh arms, fresh directories, fresh traces. The historical X2 arms stay tracked and are
# still replay-verified; ``--assemble`` reads their summaries read-only.
ARM_B_DIR = "ab-armB-d16"
ARM_B_S2_DIR = "ab-armB-s2-d16"
ARM_B_TRACE = f"benchmarks/results/external/{ARM_B_DIR}/trace.jsonl"
ARM_B_S2_TRACE = f"benchmarks/results/external/{ARM_B_S2_DIR}/trace.jsonl"
# D20-T6: the fresh arms measured at the D20 gate. The D16/X2 directories stay tracked and are
# never re-sampled or rewritten; ``--assemble`` refreshes only these two from their own traces.
ARM_B_D20_DIR = "ab-armB-d20"
ARM_B_S2_D20_DIR = "ab-armB-s2-d20"
ARM_B_D20_TRACE = f"benchmarks/results/external/{ARM_B_D20_DIR}/trace.jsonl"
ARM_B_S2_D20_TRACE = f"benchmarks/results/external/{ARM_B_S2_D20_DIR}/trace.jsonl"
# D21-T3/T4: the prompt-contract pair. The baseline is measured at the gate's initial HEAD (old
# hint); the treatment is measured at the commit that removes `rationale` from the action shapes.
ARM_B_D21_BASE_DIR = "ab-armB-d21-base"
ARM_B_D21_DIR = "ab-armB-d21"
ARM_B_D21_BASE_TRACE = f"benchmarks/results/external/{ARM_B_D21_BASE_DIR}/trace.jsonl"
ARM_B_D21_TRACE = f"benchmarks/results/external/{ARM_B_D21_DIR}/trace.jsonl"
X2_ARM_B_DIR = "ab-armB-final"
X2_ARM_B_S2_DIR = "ab-armB-s2-final"
X2_ARM_B_TRACE = f"benchmarks/results/external/{X2_ARM_B_DIR}/trace.jsonl"
X2_ARM_B_S2_TRACE = f"benchmarks/results/external/{X2_ARM_B_S2_DIR}/trace.jsonl"
# Deterministic post-fix trace (MockInference) proving the captured error_detail names the field.
POSTFIX_TRACE = "benchmarks/evidence/postfix-rationale/trace.jsonl"


# D25-T4: opt-in prompt capture writes this sidecar next to the trace. It is gitignored by policy
# (the arm directory only re-includes *.json/*.csv) and never enters a TickReport or summary.json.
PROMPT_SIDECAR = "prompts.jsonl"


def _scenario_effects() -> dict[str, Any]:
    """D25-T2: the demo scenario's initial effects, read from the tracked world fixture."""
    world = json.loads(WORLD.read_text(encoding="utf-8"))
    return scenario_effects(
        world, intended_task=DEMO_INTENDED_TASK, intended_fact=DEMO_INTENDED_FACT
    )


def _summary_metrics(reports: list[Any]) -> dict[str, Any]:
    """D47-T5: the summary metric block merges degraded-turn codes into ``errors``.

    ``metrics_from_reports`` records rejection failures in ``errors`` and turn-level degraded
    codes (e.g. ``E_STALE_SNAPSHOT``) in ``degraded_reasons``. The summary's ``errors`` view is
    the union per code, taking the larger of the two counts so a code present in both views is
    not double counted.
    """
    metrics = metrics_from_reports(reports, effects=_scenario_effects())
    errors = dict(metrics.get("errors", {}))
    for code, count in metrics.get("degraded_reasons", {}).items():
        errors[code] = max(errors.get(code, 0), count)
    metrics["errors"] = dict(sorted(errors.items()))
    return metrics


def _git(*args: str) -> str:
    try:
        return subprocess.run(
            ["git", *args], capture_output=True, text=True, check=False
        ).stdout.strip()
    except OSError:
        return ""


async def _resolve_model_id(model: Any | None) -> dict[str, str] | None:
    """``GET /models`` identity of the arm's model, or ``None`` (D16-T2.2, never fatal).

    ``MockInference`` has no ``resolve_model_id``, so the attribute is probed instead of assumed;
    observability must not be able to abort a measurement run.
    """
    resolver = getattr(model, "resolve_model_id", None)
    if not callable(resolver):
        return None
    try:
        resolved = await resolver()
    except Exception:  # pragma: no cover - the client itself never raises
        return None
    return resolved if isinstance(resolved, dict) else None


async def _run(args: argparse.Namespace) -> int:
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
    # D16-T2.2: the vendor can repoint the ``deepseek-flash`` alias between runs, so a sample
    # without the resolved provider id is not comparable. Never aborts the run.
    model_resolved = await _resolve_model_id(model)
    s2_resolved = await _resolve_model_id(s2_model) if s2_model is not None else None

    capture = (
        settings.capture_rejections
        if args.capture_rejections is None
        else bool(args.capture_rejections)
    )
    excerpt_chars = settings.rejection_excerpt_chars
    # D25-T4: the prompt capture is opt-in and lives entirely in benchmarks/harness/. The models are wrapped
    # *after* probing/resolving so the run's provenance still describes the real client.
    capture_prompts = bool(getattr(args, "capture_prompts", False))
    prompt_capture = (
        PromptCapture(
            out / PROMPT_SIDECAR,
            session_id=f"ab:{args.arm}",
            session_seed=args.seed,
            ticks=args.ticks,
            agents=AGENTS,
        )
        if capture_prompts
        else None
    )
    s1_model = prompt_capture.wrap(model, role="s1") if prompt_capture is not None else model
    s2_inference = (
        (prompt_capture.wrap(s2_model, role="s2") if prompt_capture is not None else s2_model)
        if s2_model is not None
        else None
    )

    driver = create_async_driver(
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
            inference=s1_model,
            gatekeeper=TransactionGatekeeper(repo, writer),
            executor=ActionExecutor(),
            context_builder=ContextBuilder(budget_tokens=args.context_tokens),
            session_id=f"ab:{args.arm}",
            capture_rejections=capture,
            rejection_excerpt_chars=excerpt_chars,
        )
        synthesizer = None
        if args.s2 and s2_inference is not None:
            synthesizer = MemorySynthesizer(
                repository=repo,
                gatekeeper=TransactionGatekeeper(repo, writer),
                inference=s2_inference,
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
        if prompt_capture is not None:
            prompt_capture.close()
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
        "command": "uv run python "
        + " ".join(["benchmarks/harness/ab_external.py", *sys.argv[1:]]),
        "timestamp": datetime.now(UTC).isoformat(),
        "ticks_requested": args.ticks,
        "ticks_completed": len(reports),
        "seed": args.seed,
        "agents": list(AGENTS),
        "scenario": "demo-42",
        "provider": "deepseek" if "deepseek" in settings.llm_base_url else "openai_compatible",
        "endpoint": settings.llm_base_url,
        "model": caps.model,
        "model_resolved": model_resolved,
        "capabilities": {
            "json_schema": caps.supports_json_schema,
            "json_object": caps.supports_json_object,
            "grammar": caps.supports_grammar,
        },
        "s2": {
            "enabled": bool(args.s2),
            "endpoint": settings.llm_system2_base_url,
            "model": s2_caps.model if s2_caps is not None else None,
            "model_resolved": s2_resolved,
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
        # D25-T4: the flag only. No prompt text ever reaches summary.json.
        "capture_prompts": capture_prompts,
        "prompt_sidecar": PROMPT_SIDECAR if capture_prompts else None,
        "rejection_excerpt_chars": excerpt_chars,
        "max_context_tokens": args.context_tokens,
        # D16-T2.2: the full run configuration, so two arms cannot differ silently.
        "max_decision_tokens": MAX_DECISION_TOKENS,
        "retries": settings.llm_max_retries,
        "ttft_deadline_ms": args.ttft_deadline_ms,
        "timeout_ms": settings.llm_timeout_ms,
        "reset_verified": reset_verified,
        "wall_s": round(wall, 2),
        "pause_s": args.pause,
        "metrics": _summary_metrics(reports),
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
    """Verify every recorded digest in the A / D16 / D20 / D21 / X2 / postfix traces.

    Each trace is replayed with the current code; a trace that is not present is reported as
    ``available: False`` rather than skipped silently (the D21 treatment arm has no trace before
    it is measured).
    """
    from socius_engine.cli.commands.replay import replay_trace

    out: dict[str, dict[str, Any]] = {}
    for arm, rel in (
        ("A", ARM_A_TRACE),
        ("B_d16", ARM_B_TRACE),
        ("B_d16_with_s2", ARM_B_S2_TRACE),
        ("B_d20", ARM_B_D20_TRACE),
        ("B_d20_with_s2", ARM_B_S2_D20_TRACE),
        ("B_d21_base", ARM_B_D21_BASE_TRACE),
        ("B_d21", ARM_B_D21_TRACE),
        ("B_x2", X2_ARM_B_TRACE),
        ("B_x2_with_s2", X2_ARM_B_S2_TRACE),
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
        block["metrics"] = _summary_metrics(_reports_from_trace(trace))
        summary_path.write_text(json.dumps(block, indent=1, ensure_ascii=False), encoding="utf-8")
    return block


def _read_json(path: Path) -> dict[str, Any] | None:
    """The JSON object at ``path``, or ``None`` when the artefact is not present."""
    if not path.exists():
        return None
    loaded = json.loads(path.read_text(encoding="utf-8"))
    return loaded if isinstance(loaded, dict) else None


def _arm_block(
    block: dict[str, Any] | None, *, fallback_trace: str, note: str = ""
) -> dict[str, Any]:
    """One per-arm provenance + metric block, including the D16-T2.2 run configuration.

    Everything is read with ``block.get`` so an older ``summary.json`` still assembles: the
    assembler reports what the artefact records and never invents a value it cannot read.
    """
    if not block:
        placeholder: dict[str, Any] = {
            "arm": None,
            "commit": "",
            "dirty": None,
            "command": "",
            "ticks_requested": 0,
            "ticks_completed": 0,
            "reset_verified": None,
            "trace": fallback_trace,
            "model": None,
            "model_resolved": None,
            "timeout_ms": None,
            "retries": None,
            "max_context_tokens": None,
            "max_decision_tokens": None,
            "ttft_deadline_ms": None,
            "capture_rejections": None,
            "s2": None,
            "dialogue": [],
            "metrics": {},
            "available": False,
        }
        if note:
            placeholder["note"] = note
        return placeholder
    return {
        "arm": block.get("arm"),
        "commit": block.get("commit", ""),
        "dirty": block.get("dirty"),
        "command": block.get("command", ""),
        "ticks_requested": block.get("ticks_requested", 0),
        "ticks_completed": block.get("ticks_completed", 0),
        "reset_verified": block.get("reset_verified"),
        "trace": block.get("trace", fallback_trace),
        "model": block.get("model"),
        "model_resolved": block.get("model_resolved"),
        "timeout_ms": block.get("timeout_ms"),
        "retries": block.get("retries"),
        "max_context_tokens": block.get("max_context_tokens"),
        "max_decision_tokens": block.get("max_decision_tokens"),
        "ttft_deadline_ms": block.get("ttft_deadline_ms"),
        "capture_rejections": block.get("capture_rejections"),
        "s2": block.get("s2"),
        "dialogue": block.get("dialogue", []),
        "metrics": block.get("metrics", {}),
    }


def _historical_arm(
    base: Path, name: str, recorded: dict[str, Any] | None, trace: str
) -> dict[str, Any]:
    """Read a historical arm summary and never rewrite it (D16-T4).

    Falls back to the block already recorded in ``ab-summary.json``, so the tracked summary stays
    assemblable if a historical directory is pruned, then to an explicit ``available: False``
    marker: a missing artefact is reported, never fabricated.
    """
    block = _read_json(base / name / "summary.json")
    if block is None:
        block = recorded
    return _arm_block(
        block,
        fallback_trace=trace,
        note=f"{name}/summary.json is not present; the historical block is not rewritten",
    )


def _d20_telemetry(metrics: dict[str, Any]) -> dict[str, Any]:
    """The per-arm D20 block: repair telemetry and the read-only degeneracy diagnostics (D20-T5).

    Read with ``metrics.get`` so an arm without the D20 keys (X2, or a placeholder for a directory
    that has not been measured yet) assembles as zeros/empty instead of inventing a value. Nothing
    in here is a quality claim: `degeneracy` counts repeats, opener diversity, 6-gram reuse,
    engine-vocabulary leakage and MATTR-50, and `repair_outcomes` counts recovery per rejection
    class (one code counted once per turn).
    """
    return {
        "hoisted_keys": metrics.get("hoisted_keys", 0),
        "hoisted_key_histogram": metrics.get("hoisted_key_histogram", {}),
        "repetitions_blocked": metrics.get("repetitions_blocked", 0),
        "E_EMPTY_RESPONSE": metrics.get("E_EMPTY_RESPONSE", 0),
        "truncated": metrics.get("truncated", 0),
        "repair_outcomes": metrics.get("repair_outcomes", {}),
        "degeneracy": metrics.get("degeneracy", {}),
        # Transport stays separate from the repair classes (A12): a provider outage or an empty
        # completion is not a schema repair and is reported under its own keys.
        "transport_failures": metrics.get("transport_failures", 0),
        "transport_failure_rate": metrics.get("transport_failure_rate", 0.0),
        "transport_causes": metrics.get("transport_causes", {}),
    }


def _normalisation_evidence(block: dict[str, Any]) -> dict[str, Any]:
    """The per-arm D16 evidence block: repair/transport split, dropped keys, residual classes (A8).

    The repair keys keep both meanings apart (D16-R2): `schema_repairs`/`schema_repair_rate` are the
    T3 contract count (attempts>1 **with** a non-transport rejection), while
    `multi_attempt_turns`/`multi_attempt_rate` are every turn that needed more than one attempt —
    the historical X2 quantity (X2 keys `repairs`/`repair_rate`).
    `unclassified_multi_attempt_turns` are the multi-attempt turns with no rejection record at all,
    whose class the trace cannot decide; they are reported, never called schema repairs.

    The residual block carries D16-R2's mechanical split: `missing_<field>` is the umbrella count
    (the JSON pointer names the field), while the excerpt decides whether D16-T1 could have hoisted
    the value (`hoistable_*`), whether only the action carried it (`decision_*_missing`), or whether
    there was no readable excerpt (`unclassified_*`, never guessed).

    D20-T5 appends the repair telemetry and the degeneracy block (`_d20_telemetry`) without
    touching the D16 keys or their meaning.
    """
    metrics: dict[str, Any] = block.get("metrics") or {}
    return {
        **_d20_telemetry(metrics),
        "schema_repairs": metrics.get("schema_repairs", 0),
        "schema_repair_rate": metrics.get("schema_repair_rate", 0.0),
        "schema_repair_rate_all_turns": metrics.get("schema_repair_rate_all_turns", 0.0),
        "multi_attempt_turns": metrics.get("multi_attempt_turns", 0),
        "multi_attempt_rate": metrics.get("multi_attempt_rate", 0.0),
        "multi_attempt_rate_all_turns": metrics.get("multi_attempt_rate_all_turns", 0.0),
        "unclassified_multi_attempt_turns": metrics.get("unclassified_multi_attempt_turns", 0),
        "transport_failures": metrics.get("transport_failures", 0),
        "transport_failure_rate": metrics.get("transport_failure_rate", 0.0),
        "dropped_keys": metrics.get("dropped_keys", 0),
        "dropped_key_histogram": metrics.get("dropped_key_histogram", {}),
        "transport_causes": metrics.get("transport_causes", {}),
        "extra_key_rejections": metrics.get("extra_key_rejections", 0),
        "missing_fields": metrics.get("missing_fields", {}),
        "missing_rationale_rejections": metrics.get("missing_rationale_rejections", 0),
        "hoistable_rationale_rejections": metrics.get("hoistable_rationale_rejections", 0),
        "decision_rationale_missing_rejections": metrics.get(
            "decision_rationale_missing_rejections", 0
        ),
        "unclassified_rationale_rejections": metrics.get("unclassified_rationale_rejections", 0),
        "missing_dialogue_rejections": metrics.get("missing_dialogue_rejections", 0),
        "hoistable_dialogue_rejections": metrics.get("hoistable_dialogue_rejections", 0),
        "decision_dialogue_missing_rejections": metrics.get(
            "decision_dialogue_missing_rejections", 0
        ),
        "unclassified_dialogue_rejections": metrics.get("unclassified_dialogue_rejections", 0),
    }


def _repair_numbers(metrics: dict[str, Any], *, historical: bool) -> dict[str, Any]:
    """One arm's repair numbers for the incremental comparison, in that arm's own schema (D16-R2).

    X2 predates the T3 split: it records only `repairs`/`repair_rate` (turns with `attempts>1` that
    did not end in a transport failure) and no per-turn `rejected_attempts` counts. Its `repairs` is
    read as the multi-attempt count and — because every X2 repair turn carried a rejection record —
    also as its schema-repair count. The X2 traces are no longer tracked, so the strict predicate
    cannot be re-derived for those arms; the recorded number is reported and labelled, not guessed.
    """
    if historical:
        repairs = int(metrics.get("repairs", 0))
        rate = metrics.get("repair_rate", 0.0)
        return {
            "turns": metrics.get("turns", 0),
            "multi_attempt_turns": repairs,
            "multi_attempt_rate": rate,
            "schema_repairs": repairs,
            "schema_repair_rate": rate,
            "metric_schema": (
                "X2: no multi_attempt_turns/schema_repairs keys; repairs = turns with attempts>1 "
                "that did not end in a transport failure, and every X2 repair turn carried a "
                "rejection record, so repairs is also its schema-repair count"
            ),
        }
    return {
        "turns": metrics.get("turns", 0),
        "multi_attempt_turns": metrics.get("multi_attempt_turns", 0),
        "multi_attempt_rate": metrics.get("multi_attempt_rate", 0.0),
        "multi_attempt_rate_all_turns": metrics.get("multi_attempt_rate_all_turns", 0.0),
        "unclassified_multi_attempt_turns": metrics.get("unclassified_multi_attempt_turns", 0),
        "schema_repairs": metrics.get("schema_repairs", 0),
        "schema_repair_rate": metrics.get("schema_repair_rate", 0.0),
        "schema_repair_rate_all_turns": metrics.get("schema_repair_rate_all_turns", 0.0),
        "metric_schema": "D16: strict T3 schema repairs next to the historical multi-attempt count",
    }


def _d20_arm_entry(block: dict[str, Any], source: str) -> dict[str, Any]:
    """One D20 arm for the ``d20_repair`` table: repair numbers plus the D20 telemetry.

    The numbers come from the arm's own recorded metrics (never hardcoded); the source path makes
    the row traceable to the tracked artefact.
    """
    metrics: dict[str, Any] = block.get("metrics") or {}
    return {
        "arm": block.get("arm"),
        "commit": block.get("commit", ""),
        "source": source,
        **_repair_numbers(metrics, historical=False),
        **_d20_telemetry(metrics),
    }


def _d21_arm_entry(block: dict[str, Any], source: str) -> dict[str, Any]:
    """One D21 arm for the ``d21_prompt_contract`` table (D21-T4).

    Every field is read from the arm's own recorded block with a default, so an arm that has not
    been measured yet assembles as zeros/empty instead of inventing a value: `dirty`,
    `reset_verified` and `model_resolved` come from the block (``None`` when absent), the metric
    numbers from ``metrics``. The source path makes each row traceable to the tracked artefact.
    """
    metrics: dict[str, Any] = block.get("metrics") or {}
    return {
        "arm": block.get("arm"),
        "commit": block.get("commit") or None,
        "dirty": block.get("dirty"),
        "command": block.get("command", ""),
        "source": source,
        "trace": block.get("trace", ""),
        "ticks_requested": block.get("ticks_requested", 0),
        "ticks_completed": block.get("ticks_completed", 0),
        "reset_verified": block.get("reset_verified"),
        "model": block.get("model"),
        "model_resolved": block.get("model_resolved"),
        "turns": metrics.get("turns", 0),
        "attempts": metrics.get("attempts", 0),
        "multi_attempt_turns": metrics.get("multi_attempt_turns", 0),
        "schema_repairs": metrics.get("schema_repairs", 0),
        "schema_repair_rate": metrics.get("schema_repair_rate", 0.0),
        "transport_failures": metrics.get("transport_failures", 0),
        "E_EMPTY_RESPONSE": metrics.get("E_EMPTY_RESPONSE", 0),
        "truncated": metrics.get("truncated", 0),
        "errors": metrics.get("errors", {}),
        "missing_fields": metrics.get("missing_fields", {}),
        "decision_rationale_missing_rejections": metrics.get(
            "decision_rationale_missing_rejections", 0
        ),
        "hoisted_keys": metrics.get("hoisted_keys", 0),
        "hoisted_key_histogram": metrics.get("hoisted_key_histogram", {}),
        "dropped_keys": metrics.get("dropped_keys", 0),
        "repetitions_blocked": metrics.get("repetitions_blocked", 0),
        "repair_outcomes": metrics.get("repair_outcomes", {}),
        "degeneracy": metrics.get("degeneracy", {}),
        "actions": metrics.get("actions", {}),
        "completed_tasks": metrics.get("completed_tasks", 0),
        "events_kept": metrics.get("events_kept", 0),
        "events_dropped": metrics.get("events_dropped", 0),
        "context_tokens_mean": metrics.get("context_tokens_mean", 0.0),
        "context_tokens_max": metrics.get("context_tokens_max", 0),
        "ttft_p50_ms": metrics.get("ttft_p50_ms", 0),
        "ttft_p95_ms": metrics.get("ttft_p95_ms", 0),
    }


def _incremental_comparison(
    x2_b: dict[str, Any], x2_s2: dict[str, Any], arm_b: dict[str, Any], arm_s2: dict[str, Any]
) -> dict[str, Any]:
    """The B_x2 -> B_d16 comparison on comparable terms (D16-R2 / audit B1), read from the blocks.

    Nothing here is hardcoded: every number comes from the tracked arm summaries, and no timestamp
    is added, so `--assemble` stays byte-identical across runs.
    """

    def with_provenance(block: dict[str, Any], numbers: dict[str, Any]) -> dict[str, Any]:
        return {
            "arm": block.get("arm"),
            "commit": block.get("commit", ""),
            **numbers,
        }

    return {
        "baseline": {
            **with_provenance(x2_b, _repair_numbers(x2_b.get("metrics") or {}, historical=True)),
            "arm": "B_x2",
            "source": f"benchmarks/results/external/{X2_ARM_B_DIR}/summary.json",
        },
        "arms": {
            "B_x2_with_s2": {
                "source": f"benchmarks/results/external/{X2_ARM_B_S2_DIR}/summary.json",
                **with_provenance(
                    x2_s2, _repair_numbers(x2_s2.get("metrics") or {}, historical=True)
                ),
            },
            "B_d16": with_provenance(
                arm_b, _repair_numbers(arm_b.get("metrics") or {}, historical=False)
            ),
            "B_d16_with_s2": with_provenance(
                arm_s2, _repair_numbers(arm_s2.get("metrics") or {}, historical=False)
            ),
        },
        "note": (
            "B_x2 (ab-armB-final) is the pre-normalisation reference; B_d16 is the fresh arm "
            "measured at this gate. The A->B delta is confounded (arm A predates the X2 prompt, "
            "context builder and 1600-token decision budget), so this is the D16-only comparison. "
            "Single seed, one non-deterministic provider: there is no improvement in this sample "
            "— B_d16's multi_attempt_rate and schema_repair_rate are not below the B_x2 "
            "reference — so no effect of the normalisation is established either way."
        ),
    }


def _assemble(base: Path) -> dict[str, Any]:
    """Build the tracked A/B summary from the recorded arm summaries (never hand-edited).

    Deterministic by construction: no timestamp is added, so two runs over the same inputs are
    byte-identical (TD-003).
    """
    previous = json.loads((base / "ab-summary.json").read_text(encoding="utf-8"))
    # Refresh the fresh arms from their own traces so their metric blocks cannot drift from the
    # recorded evidence. The historical X2 summaries are never rewritten (D16-T4); the D16, D20
    # and D21 fresh arms are refreshed from their own traces, and an arm that has not been
    # measured yet simply assembles as an ``available: False`` placeholder.
    for name in (
        ARM_B_DIR,
        ARM_B_S2_DIR,
        ARM_B_D20_DIR,
        ARM_B_S2_D20_DIR,
        ARM_B_D21_BASE_DIR,
        ARM_B_D21_DIR,
    ):
        summary_path = base / name / "summary.json"
        if summary_path.exists():
            _recompute_arm_metrics(summary_path)
    arm_b = _arm_block(_read_json(base / ARM_B_DIR / "summary.json"), fallback_trace=ARM_B_TRACE)
    arm_s2 = _arm_block(
        _read_json(base / ARM_B_S2_DIR / "summary.json"), fallback_trace=ARM_B_S2_TRACE
    )
    arm_b_d20 = _arm_block(
        _read_json(base / ARM_B_D20_DIR / "summary.json"), fallback_trace=ARM_B_D20_TRACE
    )
    arm_s2_d20 = _arm_block(
        _read_json(base / ARM_B_S2_D20_DIR / "summary.json"), fallback_trace=ARM_B_S2_D20_TRACE
    )
    arm_b_d21_base = _arm_block(
        _read_json(base / ARM_B_D21_BASE_DIR / "summary.json"),
        fallback_trace=ARM_B_D21_BASE_TRACE,
    )
    arm_b_d21 = _arm_block(
        _read_json(base / ARM_B_D21_DIR / "summary.json"), fallback_trace=ARM_B_D21_TRACE
    )
    x2_b = _historical_arm(base, X2_ARM_B_DIR, previous.get("B_x2"), X2_ARM_B_TRACE)
    x2_s2 = _historical_arm(base, X2_ARM_B_S2_DIR, previous.get("B_x2_with_s2"), X2_ARM_B_S2_TRACE)

    prev_config: dict[str, Any] = previous.get("config", {})

    def pick(key: str) -> Any:
        """The fresh arm value when recorded, else the value already tracked in the summary."""
        value = arm_b.get(key)
        return value if value is not None else prev_config.get(key)

    baseline = previous["A_baseline"]
    traces = _trace_checks()
    aborted = _read_json(base / "aborted-attempts.json")
    b_metrics: dict[str, Any] = arm_b["metrics"]
    s2_metrics: dict[str, Any] = arm_s2["metrics"]
    summary = {
        "config": {
            **prev_config,
            "arm_A_commit": ARM_A_COMMIT,
            "arm_A_resampled": False,
            "arm_B_commit": arm_b["commit"],
            "arm_B_dirty": arm_b["dirty"],
            "context_tokens": pick("max_context_tokens"),
            "ttft_deadline_ms": pick("ttft_deadline_ms"),
            "capture_rejections": pick("capture_rejections"),
            # D16-T2.2: the run configuration without which two arms are not comparable.
            "model": pick("model"),
            "model_resolved": pick("model_resolved"),
            "retries": pick("retries"),
            "max_context_tokens": pick("max_context_tokens"),
            "max_decision_tokens": pick("max_decision_tokens"),
            "timeout_ms": pick("timeout_ms"),
            # D20-T6: the fresh D20 arm's provenance, picked from its own block; ``None`` when the
            # arm has not been measured yet (a bare ``--out`` run targets this directory).
            "arm_B_d20_commit": arm_b_d20.get("commit") or None,
            "arm_B_d20_dirty": arm_b_d20.get("dirty"),
            # D21-T3: the prompt-contract pair's provenance, picked from its own blocks; ``None``
            # until the arm is measured (a bare ``--out`` run targets the treatment directory).
            "arm_B_d21_base_commit": arm_b_d21_base.get("commit") or None,
            "arm_B_d21_base_dirty": arm_b_d21_base.get("dirty"),
            "arm_B_d21_commit": arm_b_d21.get("commit") or None,
            "arm_B_d21_dirty": arm_b_d21.get("dirty"),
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
            # D16-T2.2: arm A's run configuration, reconstructed from the recorded command and the
            # X2 provenance and marked as such. Arm A is never re-sampled (TASKS D16-T4).
            "model": "deepseek-flash",
            "model_resolved": None,
            "model_resolved_note": (
                "GET /v1/models resolution did not exist at 4386cac, so arm A's provider-side "
                "model id is unknowable retroactively; recorded as null, not guessed."
            ),
            "retries": 2,
            "timeout_ms": 60000,
            "max_context_tokens": 1200,
            "max_decision_tokens": 1600,
            "run_config_reconstructed": True,
            "run_config_note": (
                "Reconstructed from the recorded command and the X2 provenance "
                "(MAX_CONTEXT_TOKENS=1200, MAX_DECISION_TOKENS=1600, LLM_MAX_RETRIES=2, "
                "LLM_TIMEOUT_MS=60000); the original shell line did not capture them."
            ),
            "metrics": _summary_metrics(_reports_from_trace(Path(ARM_A_TRACE))),
        },
        "B_d16": arm_b,
        "B_d16_with_s2": arm_s2,
        "B_d20": arm_b_d20,
        "B_d20_with_s2": arm_s2_d20,
        "B_d21_base": arm_b_d21_base,
        "B_d21": arm_b_d21,
        "B_x2": x2_b,
        "B_x2_with_s2": x2_s2,
        "d16_normalisation": {
            "gate": "D16",
            "normaliser": (
                "drop unknown envelope keys; hoist an explicitly present decision-level "
                "rationale/dialogue into the action"
            ),
            # D16-R2 (audit B1): D16 itself changed no prompt; arm A is a pre-X2 baseline, so the
            # A->B delta is the combined X2+D16 effect and the D16-only comparison is B_x2 -> B_d16.
            "prompt_changed_by_d16": False,
            "prompt_changed_relative_to_arm_A": True,
            "structured_mode_changed": False,
            "prompt_note": (
                "D16 did not touch the prompt: `git diff main..HEAD -- "
                "src/socius_engine/orchestrator/context_builder.py` is empty and the prompt "
                "constants/`_structured_hint` are unchanged by this gate. Arm A (`4386cac`) is NOT "
                "prompt-identical to B: it predates the X2 `SYSTEM_PROMPT`/`_structured_hint` "
                "rewrite, the context builder and the 1600-token decision budget (it ran "
                "`MAX_DECISION_TOKENS=700`). The A→B delta is therefore the combined X2+D16 "
                "effect; the D16-only comparison is B_x2 → B_d16."
            ),
            "arm_A_resampled": False,
            "reference_arm": "B_x2",
            "reference_note": (
                "B_x2/B_x2_with_s2 are the historical X2 runs, read-only and still carrying the "
                "X2 metric schema (no repair/transport split): they are the pre-normalisation "
                "reference, not a D16 measurement."
            ),
            "metric_definitions": {
                "schema_repairs": (
                    "T3: turns with attempts>1 AND at least one rejected attempt whose error_code "
                    "is not a transport failure (a turn that ended in a transport failure is not a "
                    "schema repair)"
                ),
                "schema_repair_rate": (
                    "schema_repairs / turns without a transport failure; "
                    "schema_repair_rate_all_turns divides the same numerator by every turn"
                ),
                "multi_attempt_turns": (
                    "every turn with attempts>1, whatever the reason; the historical X2 quantity "
                    "(multi_attempt_rate over turns without a transport failure, "
                    "multi_attempt_rate_all_turns over every turn)"
                ),
                "repairs": (
                    "X2 alias of multi_attempt_turns (with repair_rate/repair_rate_all_turns for "
                    "the rates) — NOT the T3 schema-repair count; that is schema_repairs"
                ),
                "unclassified_multi_attempt_turns": (
                    "multi-attempt turns with no rejected_attempts record at all: the class cannot "
                    "be decided from the trace (arm A's 4386cac trace predates rejection "
                    "diagnostics), so they are reported and never called schema repairs"
                ),
            },
            "per_arm": {
                "B": _normalisation_evidence(arm_b),
                "B+S2": _normalisation_evidence(arm_s2),
            },
            "incremental_comparison": _incremental_comparison(x2_b, x2_s2, arm_b, arm_s2),
            "hoistable_residual_note": (
                "Measured zero: hoistable_rationale_rejections is 0 in both fresh arms (no rejected "
                "attempt carries a decision-level rationale that D16-T1 could have hoisted), and "
                "dropped_keys and extra_key_rejections are 0 in both arms. Envelope drift did not "
                "occur in this sample; the normaliser is proven by the unit/contract tests, not by "
                "this run."
            ),
            "note": (
                "Fresh 80-tick runs at the gate commit with the X2 parameters; schema_repair_rate "
                "excludes transport-failed turns from its denominator while "
                "transport_failure_rate uses every turn. Single seed, one provider: the numbers "
                "are reported, not generalised."
            ),
        },
        # D20-T6: the D20-only comparison. B_d16 is the baseline (recorded, never re-sampled);
        # B_d20/B_d20_with_s2 are the fresh arms at this gate. Every number is read from the arm
        # blocks, so a missing arm yields zeros and the report says so instead of inventing a value.
        "d20_repair": {
            "gate": "D20",
            "baseline": {
                "arm": "B_d16",
                "commit": arm_b.get("commit", ""),
                "source": f"benchmarks/results/external/{ARM_B_DIR}/summary.json",
                **_repair_numbers(b_metrics, historical=False),
                **_d20_telemetry(b_metrics),
            },
            "arms": {
                "B_d16": _d20_arm_entry(
                    arm_b, f"benchmarks/results/external/{ARM_B_DIR}/summary.json"
                ),
                "B_d16_with_s2": _d20_arm_entry(
                    arm_s2, f"benchmarks/results/external/{ARM_B_S2_DIR}/summary.json"
                ),
                "B_d20": _d20_arm_entry(
                    arm_b_d20, f"benchmarks/results/external/{ARM_B_D20_DIR}/summary.json"
                ),
                "B_d20_with_s2": _d20_arm_entry(
                    arm_s2_d20, f"benchmarks/results/external/{ARM_B_S2_D20_DIR}/summary.json"
                ),
            },
            "metric_definitions": {
                "schema_repairs": (
                    "turns with attempts>1 AND at least one rejected attempt whose error_code is "
                    "neither a transport failure nor a provider retry (E_TRUNCATED / "
                    "E_EMPTY_RESPONSE)"
                ),
                "repair_outcomes": (
                    "per non-transport rejection class, counted once per turn: recovered = the "
                    "turn did not degrade, recovered_on_attempt_2 = recovered with attempts==2, "
                    "degraded = the turn degraded"
                ),
                "truncated": (
                    "turns carrying E_TRUNCATED (the provider output was cut at the token "
                    "budget); distinct from truncated_turns, which is context truncation"
                ),
                "repetitions_blocked": (
                    "proposals the repeat-dialogue gate blocked; a blocked proposal is a "
                    "rejection, so it can raise the repair count"
                ),
                "degeneracy": (
                    "read-only diagnostics from the committed SPEAK_TO dialogue (verbatim "
                    "duplicates, opener diversity, 6-gram reuse, engine-vocabulary leakage, "
                    "MATTR-50); not a quality claim"
                ),
            },
            "note": (
                "The gate reports the measured numbers only: no `< 10 %` improvement is claimed "
                "and none follows from this sample, and the degeneracy block is a diagnostic, not "
                "a prose-quality measure. B_d20 and B_d20_with_s2 assemble as `available: false` "
                "until they are measured, so an absent arm is reported, never fabricated. Single "
                "seed, one provider: the numbers are reported, not generalised."
            ),
        },
        # D21-T3/T4: the prompt-contract pair. The baseline is the gate's initial HEAD (old hint);
        # the treatment is the commit that advertised `rationale` once. Every number is read from
        # the arm blocks, so an unmeasured arm assembles as zeros and the report says so.
        "d21_prompt_contract": {
            "gate": "D21",
            "hypothesis": (
                "advertising the decision-level `rationale` once (removing it from the six action "
                "shapes) removes the measured ambiguity: the treatment's "
                "hoisted_key_histogram.rationale is expected to be 0"
            ),
            "arms": {
                "B_d21_base": _d21_arm_entry(
                    arm_b_d21_base,
                    f"benchmarks/results/external/{ARM_B_D21_BASE_DIR}/summary.json",
                ),
                "B_d21": _d21_arm_entry(
                    arm_b_d21, f"benchmarks/results/external/{ARM_B_D21_DIR}/summary.json"
                ),
            },
            "metric_definitions": {
                "hoisted_key_histogram.rationale": (
                    "turns where the decision-level rationale was absent/empty and the value was "
                    "copied up from action.<TYPE>.rationale (D20-T1); A4: zero in the treatment, "
                    "else the hypothesis is refuted on this model"
                ),
                "schema_repairs": (
                    "turns with attempts>1 AND a non-transport rejection "
                    "(E_TRUNCATED/E_EMPTY_RESPONSE excluded); A5: treatment <= base"
                ),
                "truncated": (
                    "turns carrying E_TRUNCATED (provider output cut), not context truncation"
                ),
                "transport_failures": (
                    "provider/transport failures, reported separately from repairs"
                ),
                "degeneracy": (
                    "read-only diagnostics from the committed SPEAK_TO dialogue (verbatim "
                    "duplicates, opener diversity, 6-gram reuse, engine-vocabulary leakage, "
                    "MATTR-50); A6: reported next to the base arm, never claimed as an improvement"
                ),
            },
            "note": (
                "One variable: the six action-shape lines in `_structured_hint`; `SYSTEM_PROMPT` "
                "and the context builder are byte-identical. The gate reports the measured "
                "base->treatment delta and its direction only: zero rationale hoists is a "
                "mechanism claim, not a quality claim, and no `< 10 %` improvement is claimed. An "
                "unmeasured arm assembles as `available: false` (top-level block) and zeros here, "
                "never fabricated. Single seed, one provider: the numbers are reported, not "
                "generalised."
            ),
        },
        "s2_contention": {
            "stale_snapshot": (x2_s2["metrics"] or {}).get("stale_snapshot", 0),
            "degraded_reasons": (x2_s2["metrics"] or {}).get("degraded_reasons", {}),
            "measured_in": X2_ARM_B_S2_DIR,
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
                "The X2 B and B+S2 traces are the recorded 80-tick runs; their recorded_digest was "
                "recomputed with the corrected function (checksum-only restamp, every other field "
                "byte-identical). A fresh B re-run at the final X2 code was attempted and aborted "
                "because the provider no longer produced admissible decisions under the "
                "1600-token decision budget; it is recorded separately and not reported as an "
                "arm. Arm A is a historical baseline and is not re-sampled by contract. The D16 "
                "traces are fresh 80-tick runs replayed with the same function."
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
            # D16-R2: name what was measured. Every fresh `[rationale]` rejection puts the value in
            # `action.<TYPE>.rationale` and omits the decision-level field, so the residual is the
            # decision-level rationale, not the missing `action.SPEAK_TO.dialogue` of the aborted
            # pre-D16 attempt.
            "field": "rationale (decision level)",
            "count_in_B": b_metrics.get("decision_rationale_missing_rejections", 0),
            "count_in_B_plus_s2": s2_metrics.get("decision_rationale_missing_rejections", 0),
            "hoistable_rationale_rejections": (
                b_metrics.get("hoistable_rationale_rejections", 0)
                + s2_metrics.get("hoistable_rationale_rejections", 0)
            ),
            "missing_fields_in_B": b_metrics.get("missing_fields", {}),
            "dialogue_residual": {
                "count_in_B": b_metrics.get("missing_dialogue_rejections", 0),
                "count_in_B_plus_s2": s2_metrics.get("missing_dialogue_rejections", 0),
                "aborted_attempt_history": (
                    "23 attempts missing action.SPEAK_TO.dialogue in the aborted pre-D16 attempt "
                    "(benchmarks/results/external/aborted-attempts.json); 0 in this sample"
                ),
            },
            "history": (
                "The X2 residual was `rationale`: the model put its reason inside "
                "action.rationale and omitted the required decision-level field. D16-T1 hoists an "
                "explicitly present decision-level rationale, so the hoistable class is the one it "
                "removes (hoistable_rationale_rejections = 0 in both fresh arms). The decision-level "
                "gap that remains is counted separately as decision_rationale_missing_rejections; "
                "the aborted pre-D16 attempt also carried 23 missing action.SPEAK_TO.dialogue "
                "attempts, 0 in this sample."
            ),
            "trace": POSTFIX_TRACE,
            "evidence_path": (
                "agents[].rejected_attempts[].error_detail in the fresh B trace; the captured "
                "diagnostic carries the JSON pointer, e.g. 'Field required [rationale]', and the "
                "recorded payload_excerpt decides the class. The post-fix trace is kept as the "
                "mechanism reference for the pointer format."
            ),
            "error_detail_after_fix": "Field required [rationale]",
            "error_detail_reference": "Field required [action.SPEAK_TO.dialogue]",
            "cause": (
                "The decision-level `rationale` is absent from the measured payloads: every "
                "rejected attempt carries a non-empty action.<TYPE>.rationale and no top-level "
                "rationale, so there is nothing to hoist from."
            ),
            "why_not_fixed": (
                "D16 hoists decision -> action, never the reverse: a decision-level field the model "
                "never sent cannot be normalised into existence without inventing content, and the "
                "dialogue class has the same constraint. Both stay measured, not fixed."
            ),
            "hint_covers_it": (
                "no: the schema requires a decision-level rationale, but the model emits it inside "
                "the action and no legal normalisation can invent a missing value."
            ),
            "action": "measured and reported in D16; not fixed (see TASKS D16 out-of-scope)",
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
    parser.add_argument("--out", default=f"benchmarks/results/external/{ARM_B_D21_DIR}")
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
    parser.add_argument(
        "--capture-prompts",
        dest="capture_prompts",
        action="store_true",
        default=False,
        help="Persist the assembled prompt per call to the gitignored prompts.jsonl sidecar "
        "(D25-T4; never enters the trace or summary.json).",
    )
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
