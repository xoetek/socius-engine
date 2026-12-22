"""D56-T3: the tracked 20-agent fixture runs on the mock path with deterministic activation."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from socius_engine.domain import ObservationEvent, WorldFixture
from socius_engine.graph import GraphRAGRetriever, GraphRepository, load_fixture
from socius_engine.graph.maintenance import reset_world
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
from socius_engine.simulation import ScriptedAdapter
from socius_engine.telemetry import TraceWriter

SCALE_FIXTURE = Path(__file__).resolve().parents[2] / "scenarios" / "scale-20.json"
SEED = 42
SESSION = "run:42"
DECISION = json.dumps(
    {
        "schema_version": "1.0",
        "decision_id": "00000000-0000-4000-8000-000000000001",
        "session_id": SESSION,
        "tick_id": 0,
        "agent_id": "x",
        "context_id": "00000000-0000-4000-8000-000000000002",
        "action": {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"},
        "rationale": "obserwuje",
    },
    ensure_ascii=False,
)


async def _run_once(driver: Any, tmp_path: Path, label: str) -> list[Any]:
    fixture = WorldFixture.model_validate_json(SCALE_FIXTURE.read_text(encoding="utf-8"))
    await reset_world(driver)
    await load_fixture(driver, fixture)

    repo = GraphRepository(driver)
    writer = Writer(driver)
    keys = [agent.key for agent in fixture.agents]
    queue = EventQueue()
    queue.ingest(
        ObservationEvent(
            event_id=uuid4(),
            session_id=SESSION,
            tick_id=0,
            occurred_at=datetime.now(UTC),
            kind="AGENT_SPEECH",
            source="adapter",
            actor_id=keys[0],
        )
    )
    runner = TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=MockInference([DECISION] * 200),
        gatekeeper=TransactionGatekeeper(repo, writer),
        executor=ActionExecutor(),
        context_builder=ContextBuilder(budget_tokens=1200),
        session_id=SESSION,
    )
    adapter = ScriptedAdapter()
    await adapter.initialize_world(fixture.model_dump(mode="json", by_alias=True), seed=SEED)
    trace = TraceWriter(tmp_path / f"{label}.jsonl")
    engine = TickEngine(
        adapter=adapter,
        event_queue=queue,
        trace=trace,
        session_seed=SEED,
        agents=keys,
        session_id=SESSION,
        repository=repo,
        writer=writer,
        turn_runner=runner,
        enable_planner=False,
    )
    try:
        return await engine.run(0, 3)
    finally:
        trace.close()


async def test_scale_20_fixture_runs_mock_with_activation_and_deterministic_routine(
    seeded: Any, tmp_path: Path
) -> None:
    first = await _run_once(seeded, tmp_path, "first")
    second = await _run_once(seeded, tmp_path, "second")

    assert len(first) == 3
    report0 = first[0]
    assert report0.status == "COMMIT"
    # Selective activation: the 20-agent world does not make every agent think every tick.
    assert 0.0 < report0.activation_ratio < 1.0
    assert report0.cognitive_active + report0.deferred_turns == 20
    assert len(report0.routine) == report0.deferred_turns
    assert [record.agent_id for record in report0.routine] == sorted(
        record.agent_id for record in report0.routine
    )
    assert all(record.routine_kind for record in report0.routine)
    assert all(r.status == "COMMIT" for r in first)

    # Same seed + fixture + event stream -> identical digests and routine records.
    assert [r.deterministic_digest() for r in first] == [r.deterministic_digest() for r in second]
    assert [r.routine for r in first] == [r.routine for r in second]
