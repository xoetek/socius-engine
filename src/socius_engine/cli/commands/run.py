"""``socius run`` — headless tick loop (M5: wired to Neo4j + inference).

Attaches the graph repository, the single-writer gatekeeper and the turn pipeline, so every
``ACTIVE`` turn retrieves context, calls the model, validates and commits. ``--mock`` uses the
deterministic scripted backend; otherwise the configured OpenAI-compatible endpoint is used.
"""

from __future__ import annotations

import asyncio

import typer
from rich.console import Console

from ...api.adapter_loading import load_adapter
from ...api.driver_lock import DriverLock, DriverLockError
from ...api.mock import AgentMockInference
from ...api.session import session_trace_path, validate_session_id
from ...config import get_settings
from ...domain import TickReport
from ...domain.day_clock import (
    validate_days_per_year,
    validate_night_window,
    validate_ticks_per_day,
)
from ...graph import GraphRAGRetriever, GraphRepository, Writer, open_role_connections
from ...inference import build_inference
from ...orchestrator import (
    S2_BUDGET,
    ActionExecutor,
    ActivationScheduler,
    BatchCoordinator,
    ContextBuilder,
    EventQueue,
    MemorySynthesizer,
    TickEngine,
    TransactionGatekeeper,
    TurnRunner,
)
from ...orchestrator.gatekeeper import S2_LEASE_OWNER, S2_TURN_NAMESPACE
from ...simulation import AdapterError
from ...telemetry import TraceWriter
from .common import load_world_fixture

__all__ = ["run", "AgentMockInference"]

console = Console()


def run(
    scenario: str = typer.Option("demo", help="Scenario to run."),
    ticks: int = typer.Option(10, help="Number of ticks."),
    seed: int = typer.Option(42, help="Session seed (determinism)."),
    session_id: str | None = typer.Option(
        None,
        "--session-id",
        help=(
            "Session id (default: run:<seed>). Non-default sessions write a session-scoped "
            "trace path so two sessions with the same scenario+seed never collide."
        ),
    ),
    out: str = typer.Option("traces/", help="Trace output directory."),
    adapter: str = typer.Option(
        "scripted",
        help=(
            "Environment adapter: built-in ('scripted'/'null'), an entry point name in group "
            "'socius_engine.adapters', or an explicit 'module:Class' path."
        ),
    ),
    mock: bool = typer.Option(
        False, "--mock", help="Use the deterministic mock inference backend."
    ),
    batch_size: int | None = typer.Option(
        None,
        "--batch-size",
        help=("Agents per batched inference pass (default: settings.batch_size; 1 = serial)."),
    ),
    depth: int = typer.Option(2, help="GraphRAG traversal depth (1..3)."),
    system2_enabled: bool = typer.Option(
        True, "--system2/--no-system2", help="Run the System 2 narrator (needs LLM_SYSTEM2_*)."
    ),
    system2_every: int = typer.Option(10, help="System 2 cadence in ticks."),
    ticks_per_day: int | None = typer.Option(
        None,
        "--ticks-per-day",
        help=(
            "Ticks per world day (4..240, divisible by 4; default: settings.ticks_per_day = 20)."
        ),
    ),
    days_per_year: int | None = typer.Option(
        None,
        "--days-per-year",
        help=(
            "Days per calendar year (4..400, divisible by 4; default: settings.days_per_year = 20)."
        ),
    ),
    night_start_hour: int | None = typer.Option(
        None,
        "--night-start-hour",
        help="Night window start hour in 0..23 (inclusive; default: settings = 21).",
    ),
    night_end_hour: int | None = typer.Option(
        None,
        "--night-end-hour",
        help="Night window end hour in 0..23 (exclusive; default: settings = 5).",
    ),
) -> None:
    """Run the tick loop, commit every ACTIVE turn, and write a JSONL trace."""
    try:
        env = load_adapter(adapter)
    except AdapterError as exc:
        typer.echo(f"adapter error ({type(exc).__name__}): {exc}", err=True)
        raise typer.Exit(code=2) from exc

    settings = get_settings()
    resolved_ticks_per_day = settings.ticks_per_day if ticks_per_day is None else ticks_per_day
    try:
        resolved_ticks_per_day = validate_ticks_per_day(resolved_ticks_per_day)
    except ValueError as exc:
        raise SystemExit(f"--ticks-per-day must be valid: {exc}") from exc
    resolved_days_per_year = settings.days_per_year if days_per_year is None else days_per_year
    try:
        resolved_days_per_year = validate_days_per_year(resolved_days_per_year)
    except ValueError as exc:
        raise SystemExit(f"--days-per-year must be valid: {exc}") from exc
    resolved_night_start = (
        settings.night_start_hour if night_start_hour is None else night_start_hour
    )
    resolved_night_end = settings.night_end_hour if night_end_hour is None else night_end_hour
    try:
        resolved_night_start, resolved_night_end = validate_night_window(
            resolved_night_start, resolved_night_end
        )
    except ValueError as exc:
        raise SystemExit(f"--night-start-hour/--night-end-hour must be valid: {exc}") from exc
    effective_batch_size = settings.batch_size if batch_size is None else batch_size
    if effective_batch_size < 1:
        raise SystemExit("--batch-size must be >= 1 (1 = serial)")
    fixture = load_world_fixture(scenario, seed=seed)
    agent_keys = [a.key for a in fixture.agents]
    try:
        resolved_session_id = validate_session_id(
            session_id if session_id is not None else f"run:{seed}"
        )
    except ValueError as exc:
        raise SystemExit(f"--session-id must be valid: {exc}") from exc
    trace_path = session_trace_path(
        out,
        scenario=scenario,
        seed=seed,
        session_id=resolved_session_id,
        legacy_default=True,
    )
    out_dir = trace_path.parent
    # D58-D2: exactly one writer per session trace (in-process guard + advisory lock file).
    try:
        driver_lock = DriverLock.acquire(trace_path, session_id=resolved_session_id)
    except DriverLockError as exc:
        typer.echo(f"driver lock error: {exc}", err=True)
        raise typer.Exit(code=3) from exc

    async def _main() -> list[TickReport]:
        roles = open_role_connections(
            settings.neo4j_uri,
            database=settings.neo4j_database,
            read_user=settings.neo4j_read_user,
            read_password=settings.neo4j_read_password,
            write_user=settings.neo4j_write_user,
            write_password=settings.neo4j_write_password,
        )
        async with roles:
            repo = GraphRepository(roles.reader.driver, database=settings.neo4j_database)
            writer = Writer(roles.writer.driver, database=settings.neo4j_database)
            inference = (
                AgentMockInference(agent_keys) if mock else build_inference(settings, role="s1")
            )
            batcher = (
                BatchCoordinator(inference, batch_size=effective_batch_size)
                if effective_batch_size > 1
                else None
            )
            synthesizer = None
            system2 = None
            if system2_enabled and not mock:
                system2 = build_inference(settings, role="s2")
                synthesizer = MemorySynthesizer(
                    repository=repo,
                    gatekeeper=TransactionGatekeeper(
                        repo,
                        writer,
                        lease_owner=S2_LEASE_OWNER,
                        turn_namespace=S2_TURN_NAMESPACE,
                    ),
                    inference=system2,
                    session_id=resolved_session_id,
                    every_n_ticks=max(1, system2_every),
                    context_builder=ContextBuilder(
                        budget_tokens=S2_BUDGET,
                        ticks_per_day=resolved_ticks_per_day,
                        days_per_year=resolved_days_per_year,
                        night_start_hour=resolved_night_start,
                        night_end_hour=resolved_night_end,
                    ),
                    capture_rejections=settings.capture_rejections,
                    rejection_excerpt_chars=settings.rejection_excerpt_chars,
                    ticks_per_day=resolved_ticks_per_day,
                )
            runner = TurnRunner(
                retriever=GraphRAGRetriever(repo),
                inference=inference,
                gatekeeper=TransactionGatekeeper(repo, writer),
                executor=ActionExecutor(),
                context_builder=ContextBuilder(
                    budget_tokens=settings.max_context_tokens,
                    ticks_per_day=resolved_ticks_per_day,
                    days_per_year=resolved_days_per_year,
                    night_start_hour=resolved_night_start,
                    night_end_hour=resolved_night_end,
                ),
                session_id=resolved_session_id,
                depth=depth,
                capture_rejections=settings.capture_rejections,
                rejection_excerpt_chars=settings.rejection_excerpt_chars,
            )
            engine = TickEngine(
                adapter=env,
                event_queue=EventQueue(),
                trace=trace,
                session_seed=seed,
                agents=agent_keys,
                scheduler=ActivationScheduler(cognitive_budget=settings.cognitive_budget),
                session_id=resolved_session_id,
                repository=repo,
                writer=writer,
                turn_runner=runner,
                batcher=batcher,
                synthesizer=synthesizer,
                ticks_per_day=resolved_ticks_per_day,
                days_per_year=resolved_days_per_year,
                night_start_hour=resolved_night_start,
                night_end_hour=resolved_night_end,
            )
            await env.initialize_world(fixture.model_dump(mode="json", by_alias=True), seed=seed)
            reports = await engine.run(0, ticks)
            if hasattr(inference, "close"):
                await inference.close()
            if system2 is not None and hasattr(system2, "close"):
                await system2.close()
            return reports

    try:
        trace = TraceWriter(trace_path)
    except BaseException:
        driver_lock.release()
        raise
    try:
        reports = asyncio.run(_main())
    finally:
        trace.close()
        driver_lock.release()

    committed = sum(
        1 for r in reports for a in r.agents if not a.degraded and a.action_type != "ROUTINE"
    )
    degraded = sum(1 for r in reports for a in r.agents if a.degraded)
    console.print(f"[green]run complete[/] {len(reports)} ticks → {out_dir}/trace.jsonl")
    console.print(f"committed turns={committed} degraded={degraded}")
    if reports:
        last = reports[-1]
        console.print(
            f"final tick={last.tick_id} active={last.cognitive_active} "
            f"graph_version={last.graph_version_after} digest={last.deterministic_digest()[:16]}…"
        )
        if last.system2_calls or last.system2_skipped:
            console.print(
                "system2 "
                f"calls={last.system2_calls} skipped={last.system2_skipped} "
                f"committed={last.system2_committed} rejected={last.system2_rejected} "
                f"errors={last.system2_errors}"
            )
            if last.system2_last_committed:
                console.print(f"last reflection: {last.system2_last_committed[:200]}")
            if last.system2_rejection_reasons:
                console.print(f"s2 rejection reasons: {dict(last.system2_rejection_reasons)}")
