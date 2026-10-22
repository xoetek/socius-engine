"""``socius run`` — headless tick loop (M5: wired to Neo4j + inference).

Attaches the graph repository, the single-writer gatekeeper and the turn pipeline, so every
``ACTIVE`` turn retrieves context, calls the model, validates and commits. ``--mock`` uses the
deterministic scripted backend; otherwise the configured OpenAI-compatible endpoint is used.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

import typer
from rich.console import Console

from ...config import get_settings
from ...graph import GraphRAGRetriever, GraphRepository, Neo4jConnection, Writer
from ...inference import InferenceClient, MockInference
from ...orchestrator import (
    ActionExecutor,
    ContextBuilder,
    EventQueue,
    TickEngine,
    TransactionGatekeeper,
    TurnRunner,
)
from ...simulation import NullAdapter, ScriptedAdapter
from ...telemetry import TraceWriter
from .common import load_world_fixture

__all__ = ["run"]

console = Console()


def run(
    scenario: str = typer.Option("demo", help="Scenario to run."),
    ticks: int = typer.Option(10, help="Number of ticks."),
    seed: int = typer.Option(42, help="Session seed (determinism)."),
    out: str = typer.Option("traces/", help="Trace output directory."),
    adapter: str = typer.Option("scripted", help="Environment adapter: 'scripted' or 'null'."),
    mock: bool = typer.Option(
        False, "--mock", help="Use the deterministic mock inference backend."
    ),
    depth: int = typer.Option(2, help="GraphRAG traversal depth (1..3)."),
) -> None:
    """Run the tick loop, commit every ACTIVE turn, and write a JSONL trace."""
    if adapter not in {"scripted", "null"}:
        raise SystemExit("adapter must be 'scripted' or 'null'")
    env = ScriptedAdapter() if adapter == "scripted" else NullAdapter()

    settings = get_settings()
    fixture = load_world_fixture(scenario)
    agent_keys = [a.key for a in fixture.agents]
    out_dir = Path(out) / f"{scenario}-{seed}"
    trace = TraceWriter(out_dir / "trace.jsonl")

    async def _main() -> list:
        conn = Neo4jConnection(
            settings.neo4j_uri,
            settings.neo4j_user,
            settings.neo4j_password,
            settings.neo4j_database,
        )
        async with conn:
            repo = GraphRepository(conn.driver, database=settings.neo4j_database)
            writer = Writer(conn.driver, database=settings.neo4j_database)
            inference = (
                MockInference(_mock_responses(agent_keys, ticks))
                if mock
                else InferenceClient(
                    settings.llm_base_url,
                    settings.llm_model_alias,
                    api_key=(
                        settings.llm_api_key.get_secret_value() if settings.llm_api_key else None
                    ),
                    timeout_ms=settings.llm_timeout_ms,
                    max_retries=settings.llm_max_retries,
                    seed=settings.llm_seed,
                    ttft_deadline_ms=settings.ttft_budget_ms,
                    allow_remote=settings.allow_remote,
                )
            )
            runner = TurnRunner(
                retriever=GraphRAGRetriever(repo),
                inference=inference,
                gatekeeper=TransactionGatekeeper(repo, writer),
                executor=ActionExecutor(),
                context_builder=ContextBuilder(budget_tokens=settings.max_context_tokens),
                session_id=f"run:{seed}",
                depth=depth,
            )
            engine = TickEngine(
                adapter=env,
                event_queue=EventQueue(),
                trace=trace,
                session_seed=seed,
                agents=agent_keys,
                session_id=f"run:{seed}",
                repository=repo,
                writer=writer,
                turn_runner=runner,
            )
            await env.initialize_world({}, seed=seed)
            reports = await engine.run(0, ticks)
            if hasattr(inference, "close"):
                await inference.close()  # type: ignore[union-attr]
            return reports

    reports = asyncio.run(_main())
    trace.close()

    committed = sum(
        1 for r in reports for a in r.agents if not a.degraded and a.action_type != "ROUTINE"
    )
    degraded = sum(1 for r in reports for a in r.agents if a.degraded)
    console.print(f"[green]run complete[/] {len(reports)} ticks → {out_dir}/trace.jsonl")
    console.print(f"committed turns={committed} degraded={degraded}")
    last = reports[-1]
    console.print(
        f"final tick={last.tick_id} active={last.cognitive_active} "
        f"graph_version={last.graph_version_after} digest={last.deterministic_digest()[:16]}…"
    )


def _mock_responses(agents: list[str], ticks: int) -> list[str]:
    """Deterministic scripted decisions: alternate WAIT and SPEAK_TO so turns exercise both paths."""
    import json

    out: list[str] = []
    for _ in range(ticks):
        for idx, agent in enumerate(agents):
            if idx % 2 == 0:
                payload = {
                    "schema_version": "1.0",
                    "decision_id": "00000000-0000-4000-8000-000000000000",
                    "session_id": "run",
                    "tick_id": 0,
                    "agent_id": agent,
                    "context_id": "00000000-0000-4000-8000-000000000000",
                    "action": {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"},
                    "rationale": "obserwuje",
                }
            else:
                payload = {
                    "schema_version": "1.0",
                    "decision_id": "00000000-0000-4000-8000-000000000000",
                    "session_id": "run",
                    "tick_id": 0,
                    "agent_id": agent,
                    "context_id": "00000000-0000-4000-8000-000000000000",
                    "action": {
                        "type": "SPEAK_TO",
                        "target_agent_id": f"a:{agents[0]}",
                        "dialogue": "Dobry wieczór.",
                        "rationale": "wita",
                    },
                    "dialogue": "Dobry wieczór.",
                    "rationale": "wita",
                }
            out.append(json.dumps(payload, ensure_ascii=False))
    return out
