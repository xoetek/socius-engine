"""``socius bench`` — the benchmark matrix (M8-T3).

3 configurations (`graphrag`, `vector`, `full`) × N seeds × M horizons, plus one-factor-off
ablations. Every row records the commit, seed, config, hardware, provider and model, and the context
accounting is identical across configurations (``estimate_tokens`` + the same budget).

The inference backend is the deterministic mock unless a provider is reachable; the row records
which one was used, so a mock run can never be mistaken for a latency measurement.
"""

from __future__ import annotations

import asyncio
import json
import platform
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

import typer
from rich.console import Console

from ...adapters import BaselineContext, FullContextBaseline, VectorBaseline
from ...domain.prompts_pl import BENCH_VECTOR_QUERY
from ...graph.serializer import estimate_tokens

if TYPE_CHECKING:
    from ...config import Settings
    from ...graph.snapshot import GraphContext
    from ...inference import InferenceClient, MockInference

__all__ = ["bench", "CONFIGS", "ABLATIONS"]

console = Console()

CONFIGS = ("graphrag", "vector", "full")
ABLATIONS = ("activation", "batching", "grammar")


def _git(*args: str) -> str:
    try:
        return subprocess.run(
            ["git", *args], capture_output=True, text=True, check=False
        ).stdout.strip()
    except OSError:
        return ""


def _commit() -> str:
    return _git("rev-parse", "HEAD") or "unknown"


def _dirty() -> bool:
    """A benchmark stamped on a dirty tree cannot be cited from the thesis."""
    # Output paths are results, not source: regenerating them must not mark the run dirty.
    # Harness code under benchmarks/harness/** is source and DOES mark the run dirty.
    return bool(
        _git(
            "status",
            "--porcelain",
            "--",
            ".",
            ":(exclude)benchmarks/results",
            ":(exclude)traces",
        )
    )


def _hardware() -> str:
    return f"{platform.system()}-{platform.machine()}-{platform.python_version()}"


def _build_plan(
    scenarios: list[str],
    configs: list[str],
    seeds: list[int],
    horizons: list[int],
    ablations: list[str],
) -> list[tuple[str, str, int, int, str]]:
    """Build the full matrix plan: every scenario x configs/ablations x seeds x horizons."""
    plan: list[tuple[str, str, int, int, str]] = []
    for scenario in scenarios:
        for config in configs:
            for seed in seeds:
                for horizon in horizons:
                    plan.append((scenario, config, seed, horizon, ""))
        for ablation in ablations:
            for seed in seeds:
                for horizon in horizons:
                    plan.append((scenario, "graphrag", seed, horizon, ablation))
    return plan


def _agents_from_fixture(fixture: Any) -> list[str]:
    """Agent keys in fixture order (never a hard-coded demo roster)."""
    return [str(agent.key) for agent in fixture.agents]


def _model_label(provider: str, settings: Settings | None = None) -> str:
    """Name the actual inference backend behind a row."""
    if provider == "mock":
        return "scripted-inference"
    if settings is None:
        return "unknown-external-model"
    return settings.llm_model_alias


def _system2_block() -> dict[str, Any]:
    """Honest System 2 disclosure: the benchmark matrix does not wire the narrator."""
    return {
        "enabled": False,
        "note": (
            "System 2 narrator is intentionally out of scope for the benchmark matrix and is "
            "not wired here; rows measure System 1 turns only."
        ),
    }


def _society_block(
    reports: list[Any], *, trust_graph: dict[str, Any] | None = None
) -> dict[str, Any]:
    """D56-T2: the shared society metrics block, computed by the harness metric definition.

    ``socius bench`` is a benchmark product command; the metric definition lives in
    ``benchmarks/harness/metrics.py`` and is imported lazily so the runtime package never depends
    on the harness at import time. ``trust_graph`` is the optional graph-snapshot shape (nodes /
    edges) read by the caller after the run; without it the block says ``available: False``.
    """
    try:
        from benchmarks.harness.metrics import metrics_from_reports
    except ImportError:  # script invocation from a source checkout without the repo root on path
        import sys
        from pathlib import Path

        root = Path(__file__).resolve().parents[4]
        if str(root) not in sys.path:
            sys.path.insert(0, str(root))
        from benchmarks.harness.metrics import metrics_from_reports

    return dict(metrics_from_reports(reports, trust_graph=trust_graph).get("society", {}))


def _summary_row(
    *,
    commit: str,
    dirty: bool,
    scenario: str,
    config: str,
    ablation: str,
    seed: int,
    horizon: int,
    reports: list[Any],
    agent_ticks: int,
    batched: bool,
    structured_mode: str,
    notes: str,
    consistency_ok: bool,
    provider: str,
    model: str,
    hardware: str,
    trust_graph: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build one result row; ``consistency_ok`` is the caller's real checker result."""
    active = sum(r.cognitive_active for r in reports)
    context_tokens = [a.context_tokens for r in reports for a in r.agents]
    return {
        "commit": commit,
        "dirty": dirty,
        "config": config,
        "ablation": ablation or "-",
        "scenario": scenario,
        "seed": seed,
        "ticks": horizon,
        "wall_s": round(sum(r.tick_duration_ms for r in reports) / 1000.0, 3),
        "active_turns": active,
        "agent_ticks": agent_ticks,
        "activation_ratio": round(active / max(1, agent_ticks), 4),
        "calls_per_tick": round(active / max(1, horizon), 2),
        "context_tokens_mean": round(sum(context_tokens) / max(1, len(context_tokens)), 1),
        "context_tokens_max": max(context_tokens) if context_tokens else 0,
        "degraded": sum(1 for r in reports for a in r.agents if a.degraded),
        "batched": batched,
        "activation_selective": ablation != "activation",
        "structured_mode": structured_mode,
        "notes": notes,
        "consistency_ok": bool(consistency_ok),
        "system2": _system2_block(),
        # D56-T2: additive society block (turns/tick, throughput, trust-graph shape, speech,
        # activation/routine, social-thread pointer); shared definition from the harness metrics.
        "society": _society_block(reports, trust_graph=trust_graph),
        "provider": provider,
        "model": model,
        "hardware": hardware,
    }


def bench(
    scenarios: str = typer.Option("demo", help="Comma-separated scenarios."),
    configs: str = typer.Option("graphrag,vector,full", help="Comma-separated configs."),
    seeds: str = typer.Option("1,2,3,4,5", help="Comma-separated seeds."),
    horizons: str = typer.Option("50,200", help="Comma-separated tick horizons."),
    ablations: str = typer.Option(
        "", help="Comma-separated ablation flags (activation,batching,grammar)."
    ),
    out: str = typer.Option("benchmarks/results", help="Output directory."),
    provider: str = typer.Option(
        "mock",
        "--provider",
        help="'mock' (default, no network) or 'external' (X1: uses LLM_BASE_URL + LLM_API_KEY).",
    ),
) -> None:
    """Run the benchmark matrix and write summary.csv."""
    wanted_configs = [c.strip() for c in configs.split(",") if c.strip()]
    unknown = [c for c in wanted_configs if c not in CONFIGS]
    if unknown:
        raise SystemExit(f"unknown config(s): {', '.join(unknown)} (expected {', '.join(CONFIGS)})")
    wanted_ablations = [a.strip() for a in ablations.split(",") if a.strip()]
    bad = [a for a in wanted_ablations if a not in ABLATIONS]
    if bad:
        raise SystemExit(f"unknown ablation(s): {', '.join(bad)}")

    if provider not in {"mock", "external"}:
        raise SystemExit("--provider must be 'mock' or 'external'")
    if provider == "external":
        from ...config import get_settings

        settings = get_settings()
        if settings.llm_api_key is None:
            raise SystemExit(
                "external provider requested but LLM_API_KEY is not set "
                "(add it to .env; never commit it)"
            )
        if not settings.allow_remote:
            raise SystemExit("external provider requires ALLOW_REMOTE=true")

    rows = asyncio.run(
        _run_matrix(
            provider=provider,
            scenarios=[s.strip() for s in scenarios.split(",") if s.strip()],
            configs=wanted_configs,
            seeds=[int(s) for s in seeds.split(",") if s.strip()],
            horizons=[int(h) for h in horizons.split(",") if h.strip()],
            ablations=wanted_ablations,
            out=Path(out),
        )
    )
    console.print(f"[green]bench complete[/] {len(rows)} runs → {out}/summary.csv")


async def _run_matrix(
    *,
    provider: str = "mock",
    scenarios: list[str],
    configs: list[str],
    seeds: list[int],
    horizons: list[int],
    ablations: list[str],
    out: Path,
) -> list[dict[str, Any]]:
    from ... import __version__  # noqa: F401  (ensures the package is importable)
    from ...config import get_settings
    from ...graph import (
        GraphRAGRetriever,
        GraphRepository,
        MigrationRunner,
        create_async_driver,
        load_fixture,
        provision_role_users,
    )
    from ...graph.maintenance import reset_world
    from ...graph.writer import Writer
    from ...orchestrator import (
        ActionExecutor,
        ActivationScheduler,
        BatchCoordinator,
        ConsistencyChecker,
        ContextBuilder,
        EventQueue,
        TickEngine,
        TransactionGatekeeper,
        TurnRunner,
    )
    from ...simulation import ScriptedAdapter
    from ...simulation.scripted_inference import ScriptedInference
    from ...telemetry import TraceWriter
    from .common import load_world_fixture

    out.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, Any]] = []
    commit, dirty, hardware = _commit(), _dirty(), _hardware()
    # Rejection diagnostics are wired here too (X2-T5.3): the benchmark path must be able to
    # capture the same bounded, redacted evidence as ``socius run``.
    settings = get_settings()
    budget = settings.max_context_tokens
    model_label = _model_label(provider, settings)

    from testcontainers.neo4j import Neo4jContainer  # type: ignore[import-untyped]

    with Neo4jContainer("neo4j:5.26-community", password="testpass") as container:
        driver = create_async_driver(container.get_connection_url(), auth=("neo4j", "testpass"))
        reader_driver = create_async_driver(
            container.get_connection_url(), auth=("socius_ro", "socius_ro")
        )
        writer_driver = create_async_driver(
            container.get_connection_url(), auth=("socius_rw", "socius_rw")
        )
        try:
            await MigrationRunner(driver).apply()
            await provision_role_users(
                driver,
                read_user="socius_ro",
                read_password="socius_ro",
                write_user="socius_rw",
                write_password="socius_rw",
            )

            plan = _build_plan(scenarios, configs, seeds, horizons, ablations)

            for scenario, config, seed, horizon, ablation in plan:
                await reset_world(driver)
                fixture = load_world_fixture(scenario, seed=seed)
                await load_fixture(driver, fixture)
                agent_keys = _agents_from_fixture(fixture)
                agent_ticks = horizon * len(agent_keys)

                repo = GraphRepository(reader_driver)
                writer = Writer(writer_driver)
                model: ScriptedInference | InferenceClient
                if provider == "mock":
                    model = ScriptedInference()
                else:
                    from ...inference import InferenceClient

                    s = settings
                    model = InferenceClient(
                        s.llm_base_url,
                        s.llm_model_alias,
                        api_key=s.llm_api_key.get_secret_value() if s.llm_api_key else None,
                        timeout_ms=s.llm_timeout_ms,
                        max_retries=s.llm_max_retries,
                        seed=s.llm_seed,
                        ttft_deadline_ms=s.ttft_budget_ms,
                        allow_remote=s.allow_remote,
                    )
                trace_path = (
                    out
                    / "traces"
                    / f"{config}-{seed}-{horizon}{'-' + ablation if ablation else ''}.jsonl"
                )
                trace_path.parent.mkdir(parents=True, exist_ok=True)

                context_builder = ContextBuilder(budget_tokens=budget)
                renderer = _renderer_for(config, budget=budget)
                runner = TurnRunner(
                    retriever=GraphRAGRetriever(repo),
                    context_renderer=renderer,
                    inference=cast("InferenceClient | MockInference", model),
                    gatekeeper=TransactionGatekeeper(repo, writer),
                    executor=ActionExecutor(),
                    context_builder=context_builder,
                    session_id=f"bench:{config}",
                    capture_rejections=settings.capture_rejections,
                    rejection_excerpt_chars=settings.rejection_excerpt_chars,
                )
                adapter = ScriptedAdapter()
                await adapter.initialize_world(
                    fixture.model_dump(mode="json", by_alias=True), seed=seed
                )

                queue = EventQueue()
                for tick in range(horizon):
                    external = await adapter.drain_external_events(tick)
                    seed_actors = [str(e["agent_id"]) for e in external]
                    if not seed_actors:
                        seed_actors = agent_keys[:1]
                    actors = [actor for actor in dict.fromkeys(seed_actors) if actor in agent_keys]
                    for actor in actors:
                        from ...domain import ObservationEvent

                        queue.ingest(
                            ObservationEvent(
                                event_id=__import__("uuid").uuid4(),
                                session_id="bench",
                                tick_id=tick,
                                occurred_at=__import__("datetime").datetime.now(
                                    __import__("datetime").UTC
                                ),
                                kind="AGENT_SPEECH",
                                source="adapter",
                                actor_id=actor,
                            )
                        )

                batcher = None if ablation == "batching" else BatchCoordinator(model, batch_size=16)
                trace = TraceWriter(trace_path)
                engine = TickEngine(
                    adapter=adapter,
                    event_queue=queue,
                    trace=trace,
                    session_seed=seed,
                    agents=agent_keys,
                    scheduler=ActivationScheduler(cognitive_budget=settings.cognitive_budget),
                    session_id=f"bench:{config}",
                    repository=repo,
                    writer=writer,
                    turn_runner=runner,
                    batcher=batcher,
                )
                if ablation == "activation":
                    # Real off-switch: every agent is ACTIVE every tick (no selective activation).
                    engine.scheduler.threshold = -1e9
                    engine.scheduler.cognitive_budget = 10_000
                notes = ""
                if ablation == "grammar":
                    notes = (
                        "unmeasurable with the mock backend (no decoding constraints to disable)"
                    )
                structured = "none" if ablation == "grammar" else "json_schema"

                try:
                    reports = await engine.run(0, horizon)
                finally:
                    trace.close()

                report = await ConsistencyChecker(repo).run(
                    ConsistencyChecker.select_rules(None), trace=trace_path
                )
                trust_graph: dict[str, Any] | None = None
                try:
                    shape = await repo.graph_shape()
                    trust_graph = {
                        "nodes": int(shape["nodes"]),
                        "edges": int(shape["edges"]),
                        "source": "Neo4j KNOWS graph snapshot at horizon",
                    }
                except Exception:
                    trust_graph = None
                row = _summary_row(
                    commit=commit,
                    dirty=dirty,
                    scenario=scenario,
                    config=config,
                    ablation=ablation,
                    seed=seed,
                    horizon=horizon,
                    reports=reports,
                    agent_ticks=agent_ticks,
                    batched=batcher is not None,
                    structured_mode=structured,
                    notes=notes,
                    consistency_ok=bool(report.ok),
                    provider=provider,
                    model=model_label,
                    hardware=hardware if provider == "mock" else "remote",
                    trust_graph=trust_graph,
                )
                rows.append(row)
                console.print(
                    f"  {config:8s} seed={seed} ticks={horizon:3d}"
                    f"{' abl=' + ablation if ablation else '':14s} "
                    f"active={row['active_turns']:3d} ctx={row['context_tokens_mean']}"
                )

        finally:
            await driver.close()
            await reader_driver.close()
            await writer_driver.close()

    _write_csv(rows, out / "summary.csv")
    (out / "summary.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    return rows


def _renderer_for(config: str, *, budget: int) -> Callable[[GraphContext], BaselineContext] | None:
    """Return the context renderer for a configuration (graphrag = None → ContextBuilder)."""
    if config == "vector":
        baseline = VectorBaseline()
        return lambda ctx: baseline.build(ctx, query=BENCH_VECTOR_QUERY, budget=budget)
    if config == "full":
        full = FullContextBaseline()
        return lambda ctx: full.build(ctx, budget=budget)
    return None


def _csv_cell(value: Any) -> Any:
    """Scalar cells stay unchanged; structured cells serialise as compact JSON."""
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return value


def _write_csv(rows: list[dict[str, Any]], path: Path) -> None:
    import csv

    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows([{key: _csv_cell(value) for key, value in row.items()} for row in rows])


_ = estimate_tokens  # keep the accounting reference visible in this module
