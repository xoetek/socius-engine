"""M6-T3: the procedural world seeds and runs with selective activation (Neo4j)."""

from __future__ import annotations

import json

from socius_engine.domain import ObservationEvent, WorldFixture
from socius_engine.graph import GraphRAGRetriever, GraphRepository, MigrationRunner, load_fixture
from socius_engine.graph.writer import Writer
from socius_engine.inference import MockInference
from socius_engine.orchestrator import (
    ActionExecutor,
    ContextBuilder,
    EventQueue,
    TickEngine,
    TransactionGatekeeper,
    TurnRunner,
)
from socius_engine.simulation import NullAdapter
from socius_engine.simulation.worldgen import generate_fixture
from socius_engine.telemetry import TraceWriter

DECISION = json.dumps(
    {
        "schema_version": "1.0",
        "decision_id": "00000000-0000-4000-8000-000000000001",
        "session_id": "run:42",
        "tick_id": 0,
        "agent_id": "x",
        "context_id": "00000000-0000-4000-8000-000000000002",
        "action": {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"},
        "rationale": "obserwuje",
    }
)


def test_worldgen_is_deterministic():
    a: WorldFixture = generate_fixture(100, seed=7)
    b: WorldFixture = generate_fixture(100, seed=7)
    assert a.model_dump() == b.model_dump()
    assert len(a.agents) == 100 and len(a.locations) == 10


async def test_generated_world_runs_with_activation(seeded, tmp_path):
    fixture = generate_fixture(40, seed=42, cognitive_ratio=0.1)
    await MigrationRunner(seeded).apply()
    await load_fixture(seeded, fixture)

    repo = GraphRepository(seeded)
    keys = [a.key for a in fixture.agents]
    queue = EventQueue()
    queue.ingest(
        ObservationEvent(
            event_id=__import__("uuid").uuid4(),
            session_id="run:42",
            tick_id=0,
            occurred_at=__import__("datetime").datetime.now(__import__("datetime").timezone.utc),
            kind="AGENT_SPEECH",
            source="adapter",
            actor_id=keys[0],
        )
    )
    runner = TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=MockInference([DECISION] * 20),
        gatekeeper=TransactionGatekeeper(repo, Writer(seeded)),
        executor=ActionExecutor(),
        context_builder=ContextBuilder(budget_tokens=1200),
        session_id="run:42",
    )
    env = NullAdapter()
    trace = TraceWriter(tmp_path / "t.jsonl")
    engine = TickEngine(
        adapter=env,
        event_queue=queue,
        trace=trace,
        session_seed=42,
        agents=keys,
        session_id="run:42",
        repository=repo,
        writer=Writer(seeded),
        turn_runner=runner,
    )
    await env.initialize_world({}, seed=42)
    reports = await engine.run(0, 3)
    trace.close()

    # only the evented agent (plus any starving one) thinks; the rest stay routine
    assert reports[0].cognitive_active >= 1
    assert reports[0].activation_ratio < 0.5
    assert reports[0].status == "COMMIT"
    assert all(r.degraded is False for r in reports)
