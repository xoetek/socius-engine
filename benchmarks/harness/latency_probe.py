#!/usr/bin/env python3
"""D55-T3/D3 — single-actor interactive-profile latency probe.

Measures the tick-duration distribution of one actor (``marta``) on the demo scenario with the
interactive driver profile enabled, comparing two configs over the same seeds:

* ``s2_off`` — interactive profile with the S2 barrier and no System 2 narrator (the default).
* ``s2_on``  — same profile with S2 enabled (``every_n_ticks=10`` like the A/B harness) and
  the interactive barrier enabled on every tick (``interactive_system2_every=1``).

The pause between ticks is outside the measured tick and is never part of ``tick_duration_ms``.
Usage is metered per role (S1/S2) with the same V5 ``_UsageMeter`` the A/B harness uses, and a
declared token budget guards the probe: once the summed known ``total_tokens`` exceeds
``--budget-tokens``, no further runs are started and the summary is marked ``incomplete``.

The decision rule is deterministic and computed offline from the recorded pool (no provider, no
database): if S2-on p95 is within 15 % of S2-off p95, S2 off stays the interactive default for
cost/simplicity; S2 off is the interactive default regardless.

Usage:
    uv run python benchmarks/harness/latency_probe.py \
        --ticks 20 --seeds 42,43 --configs s2_off,s2_on \
        --capture-rejections --out benchmarks/results/external/d55-latency-probe
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import platform
import statistics
import sys
import time
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

try:  # ``python benchmarks/harness/latency_probe.py`` puts ``benchmarks/harness/`` on sys.path
    from ab_external import (  # type: ignore[import-not-found]
        _git,
        _resolve_model_id,
        _summary_shaping,
        _UsageMeter,
    )
    from metrics import _percentile, metrics_from_reports  # type: ignore[import-not-found]
except ImportError:  # imported as ``benchmarks.harness.latency_probe`` (tests)
    from benchmarks.harness.ab_external import (  # type: ignore[no-redef]
        _git,
        _resolve_model_id,
        _summary_shaping,
        _UsageMeter,
    )
    from benchmarks.harness.metrics import (  # type: ignore[no-redef]
        _percentile,
        metrics_from_reports,
    )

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
from socius_engine.simulation import ScriptedAdapter
from socius_engine.telemetry import TraceWriter

try:  # D55: the orchestrator fix caps interactive repair attempts at 2 (1 repair).
    from socius_engine.orchestrator.turn import INTERACTIVE_MAX_ATTEMPTS
except ImportError:  # pragma: no cover - independent of the orchestrator landing order
    INTERACTIVE_MAX_ATTEMPTS = 2

ACTOR = "marta"
AGENTS = (ACTOR,)
WORLD = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"
CONFIGS = ("s2_off", "s2_on")
S2_EVERY_N_TICKS = 10
S1_CONTEXT_TOKENS = 1200
S2_CONTEXT_TOKENS = 3200
PROBE = "d55-single-actor-latency"
GATE = "D55"
DECISION_RULE = (
    "if S2 on p95 is within 15% of S2 off p95, the interactive default stays off for "
    "cost/simplicity; S2 off is the interactive default regardless"
)
DECISION_NOTE = (
    "S2-off is the interactive default regardless of the measured ratio; the ratio only records "
    "whether enabling S2 on the interactive barrier is within the 15% latency band."
)


def interactive_profile(*, s2_enabled: bool | None = None) -> dict[str, Any]:
    """The D55 interactive-profile descriptor recorded per run and at the top level.

    ``s2_enabled`` is only set for per-run blocks so the run records which config it measured;
    the top-level block carries the shared profile only.
    """
    profile: dict[str, Any] = {
        "enabled": True,
        "repair_cap": max(0, int(INTERACTIVE_MAX_ATTEMPTS) - 1),
        "max_attempts": int(INTERACTIVE_MAX_ATTEMPTS),
        "s2_off_barrier_default": True,
        # A host input event is submitted each tick through the D54 recorded ingress so the
        # single actor takes a turn on every probed tick (otherwise activation may defer it).
        "host_event_each_tick": True,
    }
    if s2_enabled is not None:
        profile["s2_enabled_this_run"] = s2_enabled
        profile["s2_every_n_ticks"] = S2_EVERY_N_TICKS if s2_enabled else None
    return profile


def _hardware() -> dict[str, Any]:
    """Host provenance: model/provider/seed/tick count alone do not describe a latency sample."""
    return {
        "platform": platform.platform(),
        "system": platform.system(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "cpu_count": os.cpu_count(),
        "python": platform.python_version(),
    }


def _provider(settings: Any) -> str:
    return "deepseek" if "deepseek" in settings.llm_base_url else "openai_compatible"


def _dirty() -> bool:
    return bool(
        _git(
            "status",
            "--porcelain",
            "--",
            ".",
            ":(exclude)benchmarks",
            ":(exclude)traces",
            ":(exclude).runtime",
        )
    )


def _tick_duration_block(reports: Sequence[Any]) -> dict[str, Any]:
    """Per-tick latency summary plus the raw durations (pooled later for the p95 decision)."""
    durations = [int(getattr(report, "tick_duration_ms", 0) or 0) for report in reports]
    return {
        "p50": _percentile(durations, 0.50),
        "p95": _percentile(durations, 0.95),
        "p99": _percentile(durations, 0.99),
        "mean": round(statistics.fmean(durations), 1) if durations else 0,
        "max": max(durations, default=0),
        "min": min(durations, default=0),
        "durations_ms": durations,
    }


# --- pure aggregation (no provider, no database): unit-testable -------------------------------


def _run_durations(
    runs: Sequence[Mapping[str, Any]], config: str, seed: int | None = None
) -> list[int]:
    """Raw per-tick durations for one config (optionally one seed), pooled in run order."""
    values: list[int] = []
    for run in runs:
        if run.get("config") != config:
            continue
        if seed is not None and run.get("seed") != seed:
            continue
        block = run.get("tick_duration_ms")
        raw = block.get("durations_ms") if isinstance(block, Mapping) else None
        if isinstance(raw, Sequence) and not isinstance(raw, (str, bytes)):
            values.extend(int(value) for value in raw)
    return values


def _p95(values: list[int]) -> int | None:
    return _percentile(values, 0.95) if values else None


def _delta_ratio(s2_off: int | None, s2_on: int | None) -> float | None:
    if s2_off is None or s2_on is None or s2_off <= 0:
        return None
    return round((s2_on - s2_off) / s2_off, 4)


def _within_15_percent(s2_off: int | None, s2_on: int | None) -> bool | None:
    if s2_off is None or s2_on is None:
        return None
    return s2_on <= s2_off * 1.15


def decide_s2_threshold(runs: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """D55 decision block from the recorded runs (pure, deterministic, nearest-index p95).

    Pooled p95 pools every raw duration across the seeds for each config; ``per_seed`` repeats the
    same math for each seed. Values that cannot be computed (missing durations) are ``None`` rather
    than invented zeros.
    """
    ordered = sorted(runs, key=lambda run: (str(run.get("config")), int(run.get("seed") or 0)))
    seeds = sorted({int(run["seed"]) for run in ordered if run.get("seed") is not None})
    s2_off_pooled = _p95(_run_durations(ordered, "s2_off"))
    s2_on_pooled = _p95(_run_durations(ordered, "s2_on"))
    per_seed: dict[int, dict[str, Any]] = {}
    for seed in seeds:
        off = _p95(_run_durations(ordered, "s2_off", seed))
        on = _p95(_run_durations(ordered, "s2_on", seed))
        per_seed[seed] = {
            "s2_off_p95_ms": off,
            "s2_on_p95_ms": on,
            "p95_delta_ratio": _delta_ratio(off, on),
            "within_15_percent": _within_15_percent(off, on),
        }
    return {
        "rule": DECISION_RULE,
        "s2_off_pooled_p95_ms": s2_off_pooled,
        "s2_on_pooled_p95_ms": s2_on_pooled,
        "p95_delta_ratio": _delta_ratio(s2_off_pooled, s2_on_pooled),
        "within_15_percent": _within_15_percent(s2_off_pooled, s2_on_pooled),
        "per_seed": per_seed,
        "interactive_default": "s2_off",
        "note": DECISION_NOTE,
    }


def _aggregate_usage(runs: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Sum the per-run V5 ``usage`` blocks; unknown token fields stay ``None``."""
    calls = 0
    attempts = 0
    wall_s = 0.0
    token_values: dict[str, list[int]] = {
        "prompt_tokens": [],
        "completion_tokens": [],
        "total_tokens": [],
    }
    reported = False
    for run in runs:
        usage = run.get("usage")
        if not isinstance(usage, Mapping):
            continue
        calls += int(usage.get("calls", 0) or 0)
        attempts += int(usage.get("attempts", 0) or 0)
        wall_s += float(usage.get("wall_s", 0.0) or 0.0)
        for field in token_values:
            value = usage.get(field)
            if isinstance(value, int) and not isinstance(value, bool):
                token_values[field].append(value)
        reported = reported or bool(usage.get("tokens_reported", False))

    def total(field: str) -> int | None:
        values = token_values[field]
        return sum(values) if values else None

    return {
        "calls": calls,
        "attempts": attempts,
        "prompt_tokens": total("prompt_tokens"),
        "completion_tokens": total("completion_tokens"),
        "total_tokens": total("total_tokens"),
        "tokens_reported": reported,
        "wall_s": round(wall_s, 2),
    }


def _known_total_tokens(runs: Sequence[Mapping[str, Any]]) -> int | None:
    values = [
        int(run["usage"]["total_tokens"])
        for run in runs
        if isinstance(run.get("usage"), Mapping)
        and isinstance(run["usage"].get("total_tokens"), int)
        and not isinstance(run["usage"].get("total_tokens"), bool)
    ]
    return sum(values) if values else None


def build_probe_summary(
    *,
    runs: Sequence[Mapping[str, Any]],
    ticks: int,
    seeds: Sequence[int],
    configs: Sequence[str],
    declared_budget_tokens: int,
    commit: str = "",
    dirty: bool = False,
    command: str = "",
    timestamp: str = "",
    hardware: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Assemble the top-level ``summary.json`` object (pure; no provider, no database, no clock).

    ``runs`` are sorted by ``(config, seed)``; usage, budget and the S2 decision are all derived
    from the recorded runs. The budget guard is deterministic: ``budget_ok`` is true only when
    tokens were reported, stay within the declared budget and no run (or the guard) is incomplete.
    """
    ordered = sorted(runs, key=lambda run: (str(run.get("config")), int(run.get("seed") or 0)))
    usage = _aggregate_usage(ordered)
    total_tokens = usage["total_tokens"]
    budget_exceeded = total_tokens is not None and total_tokens > declared_budget_tokens

    reasons: list[str] = []
    for run in ordered:
        if run.get("incomplete"):
            reasons.append(
                f"{run.get('config')}/seed={run.get('seed')}: "
                f"{run.get('incomplete_reason') or 'incomplete'}"
            )
    if budget_exceeded:
        reasons.append(
            f"token budget exceeded: total_tokens {total_tokens} > declared_budget_tokens "
            f"{declared_budget_tokens}"
        )
    runs_planned = len(list(configs)) * len(list(seeds))
    if len(ordered) < runs_planned and not reasons:
        reasons.append(f"runs_completed {len(ordered)} < runs_planned {runs_planned}")
    incomplete = bool(reasons)
    budget_ok = (
        total_tokens is not None and total_tokens <= declared_budget_tokens and not incomplete
    )

    first = ordered[0] if ordered else {}
    return {
        "probe": PROBE,
        "gate": GATE,
        "commit": commit,
        "dirty": dirty,
        "command": command,
        "timestamp": timestamp,
        "actor": ACTOR,
        "agents": list(AGENTS),
        "fixture": "world/demo_v1.json",
        "scenario": "demo",
        "ticks_per_config": int(ticks),
        "seeds": [int(seed) for seed in seeds],
        "configs": [str(config) for config in configs],
        "provider": first.get("provider"),
        "endpoint": first.get("endpoint"),
        "model": first.get("model"),
        "model_resolved": first.get("model_resolved"),
        "capabilities": first.get("capabilities"),
        "interactive_profile": interactive_profile(),
        "declared_budget_tokens": int(declared_budget_tokens),
        "usage": usage,
        "budget_tokens_used": total_tokens,
        "budget_ok": budget_ok,
        "incomplete": incomplete,
        "incomplete_reason": "; ".join(reasons) if reasons else None,
        "runs_planned": runs_planned,
        "runs_completed": len(ordered),
        "runs": ordered,
        "decision": decide_s2_threshold(ordered),
        "hardware": dict(hardware) if hardware is not None else None,
    }


# --- provider probe ---------------------------------------------------------------------------


async def _run_one(
    args: argparse.Namespace,
    *,
    config: str,
    seed: int,
    settings: Any,
    database: str,
    out: Path,
) -> dict[str, Any]:
    """Run one (config, seed) probe arm and return its summary dict."""
    session_id = f"d55probe:{config}:{seed}"
    run_settings = settings.model_copy(update={"ttft_budget_ms": args.ttft_deadline_ms})
    s2_enabled = config == "s2_on"

    model = build_inference(run_settings, role="s1")
    s2_model = build_inference(run_settings, role="s2") if s2_enabled else None
    caps = await model.probe()
    s2_caps = await s2_model.probe() if s2_model is not None else None
    model_resolved = await _resolve_model_id(model)
    s2_resolved = await _resolve_model_id(s2_model) if s2_model is not None else None

    capture = bool(args.capture_rejections)
    excerpt_chars = settings.rejection_excerpt_chars
    # Meter the real clients after probe/resolve so provenance still describes the unwrapped client.
    s1_meter = _UsageMeter(model)
    s2_meter = _UsageMeter(s2_model) if s2_model is not None else None
    meters = [meter for meter in (s1_meter, s2_meter) if meter is not None]

    trace_path = out / f"trace-{config}-{seed}.jsonl"
    trace: TraceWriter | None = None
    synthesizer: MemorySynthesizer | None = None
    driver = create_async_driver(
        settings.neo4j_uri, auth=(settings.neo4j_user, settings.neo4j_password)
    )
    try:
        await reset_world(driver, database=database)
        await MigrationRunner(driver, database=database).apply()
        fixture = WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))
        await load_fixture(driver, fixture, database=database)

        repo = GraphRepository(driver, database=database)
        writer = Writer(driver, database=database)
        state = await repo.world_state()
        reset_verified = state["tick"] == 0 and state["graph_version"] == 0

        runner = TurnRunner(
            retriever=GraphRAGRetriever(repo),
            inference=s1_meter,
            gatekeeper=TransactionGatekeeper(repo, writer),
            executor=ActionExecutor(),
            context_builder=ContextBuilder(budget_tokens=S1_CONTEXT_TOKENS),
            session_id=session_id,
            capture_rejections=capture,
            rejection_excerpt_chars=excerpt_chars,
            max_attempts=int(INTERACTIVE_MAX_ATTEMPTS),
        )
        if s2_enabled and s2_meter is not None:
            synthesizer = MemorySynthesizer(
                repository=repo,
                gatekeeper=TransactionGatekeeper(repo, writer),
                inference=s2_meter,
                session_id=session_id,
                every_n_ticks=S2_EVERY_N_TICKS,
                context_builder=ContextBuilder(budget_tokens=S2_CONTEXT_TOKENS),
                capture_rejections=capture,
                rejection_excerpt_chars=excerpt_chars,
            )

        adapter = ScriptedAdapter()
        await adapter.initialize_world({}, seed=seed)
        trace = TraceWriter(trace_path)
        engine = TickEngine(
            adapter=adapter,
            event_queue=EventQueue(),
            trace=trace,
            session_seed=seed,
            agents=list(AGENTS),
            session_id=session_id,
            repository=repo,
            writer=writer,
            turn_runner=runner,
            synthesizer=synthesizer,
            enable_planner=True,
            interactive=True,
            interactive_system2_every=(1 if s2_enabled else None),
        )

        started = time.perf_counter()
        reports = []
        for tick in range(args.ticks):
            if tick:
                await asyncio.sleep(args.pause)
            host_rows = [
                {
                    "agent_id": ACTOR,
                    "summary": f"host input tick {tick}",
                    "target_ids": [ACTOR],
                }
            ]
            reports.append(await engine.run_tick(tick, host_external=host_rows))
        wall = time.perf_counter() - started

        # Let an in-flight narrator finish so its usage is counted (never awaited by a tick).
        if synthesizer is not None:
            for _ in range(40):
                if not getattr(synthesizer, "_running", False):
                    break
                await asyncio.sleep(0.25)
    finally:
        if trace is not None:
            trace.close()
        await driver.close()
        await model.close()
        if s2_model is not None:
            await s2_model.close()

    metrics = metrics_from_reports(reports)
    extras = _summary_shaping(
        reports=reports,
        ticks_requested=args.ticks,
        metrics=metrics,
        meters=meters,
        wall_s=wall,
    )
    return {
        "config": config,
        "seed": seed,
        "ticks_requested": args.ticks,
        "ticks_completed": len(reports),
        "wall_s": round(wall, 2),
        "pause_s": args.pause,
        "capture_rejections": capture,
        "database": database,
        "provider": _provider(settings),
        "endpoint": settings.llm_base_url,
        "model": caps.model,
        "model_resolved": model_resolved,
        "capabilities": {
            "json_schema": caps.supports_json_schema,
            "json_object": caps.supports_json_object,
            "grammar": caps.supports_grammar,
        },
        "s2": {
            "enabled": s2_enabled,
            "endpoint": settings.llm_system2_base_url if s2_enabled else None,
            "model": s2_caps.model if s2_caps is not None else None,
            "model_resolved": s2_resolved,
            "every_n_ticks": S2_EVERY_N_TICKS if s2_enabled else None,
            "committed": len(getattr(synthesizer, "committed", []) or [])
            if synthesizer is not None
            else 0,
            "rejected": len(getattr(synthesizer, "rejected", []) or [])
            if synthesizer is not None
            else 0,
        },
        "interactive_profile": interactive_profile(s2_enabled=s2_enabled),
        "tick_duration_ms": _tick_duration_block(reports),
        "metrics": metrics,
        "rejection_excerpt_chars": excerpt_chars,
        "retries": settings.llm_max_retries,
        "ttft_deadline_ms": args.ttft_deadline_ms,
        "reset_verified": reset_verified,
        "trace": str(trace_path),
        "commit": _git("rev-parse", "HEAD"),
        "dirty": _dirty(),
        "command": "uv run python "
        + " ".join(["benchmarks/harness/latency_probe.py", *sys.argv[1:]]),
        "timestamp": datetime.now(UTC).isoformat(),
        **extras,
    }


async def _run(args: argparse.Namespace) -> int:
    settings = get_settings()
    database = args.database or settings.neo4j_database
    seeds = _parse_seeds(args.seeds)
    configs = _parse_configs(args.configs)
    out = Path(args.out)

    trace_paths = [out / f"trace-{config}-{seed}.jsonl" for config in configs for seed in seeds]
    existing = [path for path in trace_paths if path.exists()]
    if existing and not args.force:
        raise SystemExit(f"refusing to reuse run directory: {existing[0]} already exists")
    out.mkdir(parents=True, exist_ok=True)

    runs: list[dict[str, Any]] = []
    budget_guard_stopped = False
    for config in configs:
        for seed in seeds:
            known = _known_total_tokens(runs)
            if known is not None and known > args.budget_tokens:
                budget_guard_stopped = True
                break
            runs.append(
                await _run_one(
                    args, config=config, seed=seed, settings=settings, database=database, out=out
                )
            )
        if budget_guard_stopped:
            break

    summary = build_probe_summary(
        runs=runs,
        ticks=args.ticks,
        seeds=seeds,
        configs=configs,
        declared_budget_tokens=args.budget_tokens,
        commit=_git("rev-parse", "HEAD"),
        dirty=_dirty(),
        command="uv run python " + " ".join(["benchmarks/harness/latency_probe.py", *sys.argv[1:]]),
        timestamp=datetime.now(UTC).isoformat(),
        hardware=_hardware(),
    )
    text = json.dumps(summary, indent=1, ensure_ascii=False)
    (out / "summary.json").write_text(text, encoding="utf-8")
    print(text, flush=True)
    return 0


def _parse_seeds(raw: str) -> list[int]:
    seeds = [int(part) for part in raw.split(",") if part.strip()]
    if not seeds:
        raise ValueError("--seeds must name at least one seed")
    return seeds


def _parse_configs(raw: str) -> list[str]:
    configs = [part.strip() for part in raw.split(",") if part.strip()]
    if not configs:
        raise ValueError("--configs must name at least one config")
    unknown = sorted(set(configs) - set(CONFIGS))
    if unknown:
        raise ValueError(f"--configs has unknown config(s): {unknown}")
    return configs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ticks", type=int, default=20)
    parser.add_argument("--seeds", default="42,43", help="Comma-separated seeds.")
    parser.add_argument(
        "--configs",
        default="s2_off,s2_on",
        help="Comma-separated configs (subset of s2_off,s2_on).",
    )
    parser.add_argument("--out", default="benchmarks/results/external/d55-latency-probe")
    parser.add_argument(
        "--pause",
        type=float,
        default=2.0,
        help="Seconds between ticks (never counted in tick_duration_ms).",
    )
    parser.add_argument(
        "--budget-tokens",
        dest="budget_tokens",
        type=int,
        default=600_000,
        help="Declared token budget; the probe stops starting further runs once exceeded.",
    )
    parser.add_argument(
        "--database",
        default=None,
        help="Neo4j database (default: settings.neo4j_database).",
    )
    parser.add_argument(
        "--ttft-deadline-ms",
        dest="ttft_deadline_ms",
        type=int,
        default=30_000,
        help="First-token budget for a remote provider (local default is 1 500).",
    )
    parser.add_argument(
        "--capture-rejections",
        dest="capture_rejections",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Store bounded, redacted rejection excerpts (default: on; required for the probe).",
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    try:
        _parse_seeds(args.seeds)
        _parse_configs(args.configs)
    except ValueError as exc:
        parser.error(str(exc))
    raise SystemExit(asyncio.run(_run(args)))


if __name__ == "__main__":
    main()
