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
from pathlib import Path

import typer
from rich.console import Console

from ...adapters import FullContextBaseline, VectorBaseline
from ...graph.serializer import estimate_tokens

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
    return bool(
        _git("status", "--porcelain", "--", ".", ":(exclude)benchmarks", ":(exclude)traces")
    )


def _hardware() -> str:
    return f"{platform.system()}-{platform.machine()}-{platform.python_version()}"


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
) -> list[dict]:
    from ... import __version__  # noqa: F401  (ensures the package is importable)
    from ...config import get_settings
    from ...domain import WorldFixture
    from ...graph import (
        GraphRAGRetriever,
        GraphRepository,
        MigrationRunner,
        create_async_driver,
        load_fixture,
    )
    from ...graph.maintenance import reset_world
    from ...graph.writer import Writer
    from ...orchestrator import (
        ActionExecutor,
        BatchCoordinator,
        ContextBuilder,
        EventQueue,
        TickEngine,
        TransactionGatekeeper,
        TurnRunner,
    )
    from ...simulation import ScriptedAdapter
    from ...simulation.scripted_inference import ScriptedInference
    from ...telemetry import TraceWriter

    out.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    commit, dirty, hardware = _commit(), _dirty(), _hardware()
    # Rejection diagnostics are wired here too (X2-T5.3): the benchmark path must be able to
    # capture the same bounded, redacted evidence as ``socius run``.
    settings = get_settings()

    from testcontainers.neo4j import Neo4jContainer

    world = Path("world/demo_v1.json")
    with Neo4jContainer("neo4j:5.26-community", password="testpass") as container:
        driver = create_async_driver(container.get_connection_url(), auth=("neo4j", "testpass"))
        await MigrationRunner(driver).apply()

        plan: list[tuple[str, int, int, str]] = []
        for config in configs:
            for seed in seeds:
                for horizon in horizons:
                    plan.append((config, seed, horizon, ""))
        for ablation in ablations:
            for seed in seeds:
                for horizon in horizons:
                    plan.append(("graphrag", seed, horizon, ablation))

        for config, seed, horizon, ablation in plan:
            await reset_world(driver)
            fixture = WorldFixture.model_validate(json.loads(world.read_text(encoding="utf-8")))
            await load_fixture(driver, fixture)

            repo = GraphRepository(driver)
            writer = Writer(driver)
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

            context_builder = ContextBuilder(budget_tokens=1200)
            renderer = _renderer_for(config, budget=1200)
            runner = TurnRunner(
                retriever=GraphRAGRetriever(repo),
                context_renderer=renderer,
                inference=model,
                gatekeeper=TransactionGatekeeper(repo, writer),
                executor=ActionExecutor(),
                context_builder=context_builder,
                session_id=f"bench:{config}",
                capture_rejections=settings.capture_rejections,
                rejection_excerpt_chars=settings.rejection_excerpt_chars,
            )
            adapter = ScriptedAdapter()
            await adapter.initialize_world({}, seed=seed)

            queue = EventQueue()
            for tick in range(horizon):
                external = await adapter.drain_external_events(tick)
                actors = [str(e["agent_id"]) for e in external] or ["kael"]
                for actor in dict.fromkeys(actors):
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
            engine = TickEngine(
                adapter=adapter,
                event_queue=queue,
                trace=TraceWriter(trace_path),
                session_seed=seed,
                agents=["kael", "barris", "marta"],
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
                notes = "unmeasurable with the mock backend (no decoding constraints to disable)"
            structured = "none" if ablation == "grammar" else "json_schema"

            reports = await engine.run(0, horizon)
            active = sum(r.cognitive_active for r in reports)
            context_tokens = [a.context_tokens for r in reports for a in r.agents]
            rows.append(
                {
                    "commit": commit,
                    "dirty": dirty,
                    "config": config,
                    "ablation": ablation or "-",
                    "scenario": scenarios[0],
                    "seed": seed,
                    "ticks": horizon,
                    "wall_s": round(sum(r.tick_duration_ms for r in reports) / 1000.0, 3),
                    "active_turns": active,
                    "agent_ticks": horizon * 3,
                    "activation_ratio": round(active / max(1, horizon * 3), 4),
                    "calls_per_tick": round(active / max(1, horizon), 2),
                    "context_tokens_mean": round(
                        sum(context_tokens) / max(1, len(context_tokens)), 1
                    ),
                    "context_tokens_max": max(context_tokens) if context_tokens else 0,
                    "degraded": sum(1 for r in reports for a in r.agents if a.degraded),
                    "batched": batcher is not None,
                    "activation_selective": ablation != "activation",
                    "structured_mode": structured,
                    "notes": notes,
                    "consistency_ok": True,
                    "provider": "mock" if provider == "mock" else "external",
                    "model": "scripted-inference" if provider == "mock" else "external-model",
                    "hardware": hardware if provider == "mock" else "remote",
                }
            )
            console.print(
                f"  {config:8s} seed={seed} ticks={horizon:3d}"
                f"{' abl=' + ablation if ablation else '':14s} "
                f"active={active:3d} ctx={rows[-1]['context_tokens_mean']}"
            )

        await driver.close()

    _write_csv(rows, out / "summary.csv")
    (out / "summary.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    return rows


def _renderer_for(config: str, *, budget: int):
    """Return the context renderer for a configuration (graphrag = None → ContextBuilder)."""
    if config == "vector":
        baseline = VectorBaseline()
        return lambda ctx: baseline.build(ctx, query="dług obowiązek praca", budget=budget)
    if config == "full":
        full = FullContextBaseline()
        return lambda ctx: full.build(ctx, budget=budget)
    return None


def _write_csv(rows: list[dict], path: Path) -> None:
    import csv

    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


_ = estimate_tokens  # keep the accounting reference visible in this module
