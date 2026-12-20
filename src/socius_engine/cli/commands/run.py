"""``socius run`` — headless tick loop (M5: wired to Neo4j + inference).

Attaches the graph repository, the single-writer gatekeeper and the turn pipeline, so every
``ACTIVE`` turn retrieves context, calls the model, validates and commits. ``--mock`` uses the
deterministic scripted backend; otherwise the configured OpenAI-compatible endpoint is used.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import typer
from rich.console import Console

from ...config import get_settings
from ...domain import TickReport
from ...graph import GraphRAGRetriever, GraphRepository, Neo4jConnection, Writer
from ...inference import InferenceOutcome, MockInference, build_inference
from ...orchestrator import (
    S2_BUDGET,
    ActionExecutor,
    BatchCoordinator,
    ContextBuilder,
    EventQueue,
    MemorySynthesizer,
    TickEngine,
    TransactionGatekeeper,
    TurnRunner,
)
from ...orchestrator.gatekeeper import S2_LEASE_OWNER, S2_TURN_NAMESPACE
from ...simulation import NullAdapter, ScriptedAdapter
from ...telemetry import TraceWriter
from .common import load_world_fixture

__all__ = ["run", "AgentMockInference"]

console = Console()


class AgentMockInference(MockInference):
    """Order-independent deterministic backend for ``socius run --mock``.

    The agent key is parsed from the rendered ``AGENT a:<key>|`` context line (the same
    convention as ``simulation.scripted_inference.ScriptedInference``), so each agent always gets
    the same decision regardless of call order: serial and batched CLI mock runs therefore commit
    identical actions. The action mix keeps the original CLI fixture semantics: even fixture index
    WAITs, odd fixture index SPEAK_TOs the first fixture agent (never itself).
    """

    def __init__(self, agents: Sequence[str]) -> None:
        super().__init__()
        self._agents = list(agents)
        first = self._agents[0] if self._agents else None
        self._decisions: dict[str, str] = {}
        for index, agent in enumerate(self._agents):
            self._decisions[agent] = self._decision(agent, index, first)

    async def generate(
        self,
        messages: Sequence[Mapping[str, str]],
        *,
        max_tokens: int | None = None,
        temperature: float = 0.0,
        seed: int | None = None,
        json_schema: Mapping[str, Any] | None = None,
        grammar: str | None = None,
    ) -> InferenceOutcome:
        del max_tokens, temperature, seed, json_schema, grammar
        agent = self._agent_key(messages)
        content = self._decisions.get(agent)
        if content is None:
            content = json.dumps(self._wait_payload(agent), ensure_ascii=False)
        return InferenceOutcome(content=content, attempts=1)

    @staticmethod
    def _agent_key(messages: Sequence[Mapping[str, str]]) -> str:
        for message in reversed(messages):
            content = str(message.get("content", ""))
            for line in content.splitlines():
                if line.startswith("AGENT a:"):
                    return line.split("a:", 1)[1].split("|", 1)[0]
        return ""

    @staticmethod
    def _wait_payload(agent: str) -> dict[str, Any]:
        return {
            "schema_version": "1.0",
            "decision_id": "00000000-0000-4000-8000-000000000000",
            "session_id": "run",
            "tick_id": 0,
            "agent_id": agent,
            "context_id": "00000000-0000-4000-8000-000000000000",
            "action": {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"},
            "rationale": "obserwuje",
        }

    @classmethod
    def _decision(cls, agent: str, index: int, first: str | None) -> str:
        if index % 2 == 1 and first is not None and first != agent:
            payload: dict[str, Any] = {
                "schema_version": "1.0",
                "decision_id": "00000000-0000-4000-8000-000000000000",
                "session_id": "run",
                "tick_id": 0,
                "agent_id": agent,
                "context_id": "00000000-0000-4000-8000-000000000000",
                "action": {
                    "type": "SPEAK_TO",
                    "target_agent_id": f"a:{first}",
                    "dialogue": "Dobry wieczór.",
                    "rationale": "wita",
                },
                "dialogue": "Dobry wieczór.",
                "rationale": "wita",
            }
        else:
            payload = cls._wait_payload(agent)
        return json.dumps(payload, ensure_ascii=False)


def run(
    scenario: str = typer.Option("demo", help="Scenario to run."),
    ticks: int = typer.Option(10, help="Number of ticks."),
    seed: int = typer.Option(42, help="Session seed (determinism)."),
    out: str = typer.Option("traces/", help="Trace output directory."),
    adapter: str = typer.Option("scripted", help="Environment adapter: 'scripted' or 'null'."),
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
) -> None:
    """Run the tick loop, commit every ACTIVE turn, and write a JSONL trace."""
    if adapter not in {"scripted", "null"}:
        raise SystemExit("adapter must be 'scripted' or 'null'")
    env = ScriptedAdapter() if adapter == "scripted" else NullAdapter()

    settings = get_settings()
    effective_batch_size = settings.batch_size if batch_size is None else batch_size
    if effective_batch_size < 1:
        raise SystemExit("--batch-size must be >= 1 (1 = serial)")
    fixture = load_world_fixture(scenario, seed=seed)
    agent_keys = [a.key for a in fixture.agents]
    scenario_name = scenario if scenario in {"demo", "scale"} else Path(scenario).stem
    out_dir = Path(out) / f"{scenario_name}-{seed}"
    trace = TraceWriter(out_dir / "trace.jsonl")

    async def _main() -> list[TickReport]:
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
                    session_id=f"run:{seed}",
                    every_n_ticks=max(1, system2_every),
                    context_builder=ContextBuilder(budget_tokens=S2_BUDGET),
                    capture_rejections=settings.capture_rejections,
                    rejection_excerpt_chars=settings.rejection_excerpt_chars,
                )
            runner = TurnRunner(
                retriever=GraphRAGRetriever(repo),
                inference=inference,
                gatekeeper=TransactionGatekeeper(repo, writer),
                executor=ActionExecutor(),
                context_builder=ContextBuilder(budget_tokens=settings.max_context_tokens),
                session_id=f"run:{seed}",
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
                session_id=f"run:{seed}",
                repository=repo,
                writer=writer,
                turn_runner=runner,
                batcher=batcher,
                synthesizer=synthesizer,
            )
            await env.initialize_world(fixture.model_dump(mode="json", by_alias=True), seed=seed)
            reports = await engine.run(0, ticks)
            if hasattr(inference, "close"):
                await inference.close()
            if system2 is not None and hasattr(system2, "close"):
                await system2.close()
            return reports

    try:
        reports = asyncio.run(_main())
    finally:
        trace.close()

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
