"""D37-T2: generate → load → seed → mock tick on a generated world (Neo4j)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from typer.testing import CliRunner

from socius_engine.cli.commands.common import load_world_fixture
from socius_engine.cli.main import app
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

SESSION = "d37:gen-world"


def _wait(agent: str) -> str:
    return json.dumps(
        {
            "schema_version": "1.0",
            "decision_id": "00000000-0000-4000-8000-000000000001",
            "session_id": SESSION,
            "tick_id": 0,
            "agent_id": agent,
            "context_id": "00000000-0000-4000-8000-000000000002",
            "action": {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"},
            "rationale": "obserwuje",
        },
        ensure_ascii=False,
    )


def _activate_all(queue: EventQueue, agents: list[str]) -> None:
    for agent in agents:
        queue.ingest(
            ObservationEvent(
                event_id=uuid4(),
                session_id=SESSION,
                tick_id=0,
                occurred_at=datetime.now(UTC),
                kind="AGENT_SPEECH",
                source="adapter",
                actor_id=agent,
            )
        )


async def test_generated_world_loads_seeds_and_runs_one_mock_tick(seeded: Any, tmp_path: Path):
    out = tmp_path / "village.json"
    cli = CliRunner()
    result = cli.invoke(
        app,
        [
            "gen-world",
            "--agents",
            "4",
            "--seed",
            "7",
            "--cognitive-ratio",
            "0.5",
            "--out",
            str(out),
        ],
    )
    assert result.exit_code == 0, result.output
    assert out.exists()

    raw = out.read_text(encoding="utf-8")
    assert '"from"' in raw
    assert '"from_key"' not in raw

    fixture = WorldFixture.model_validate_json(raw)
    loaded = load_world_fixture(str(out))
    assert loaded.model_dump(mode="json", by_alias=True) == fixture.model_dump(
        mode="json", by_alias=True
    )
    assert len(fixture.agents) == 4
    assert len(fixture.locations) >= 2

    await reset_world(seeded)
    await load_fixture(seeded, fixture)

    adapter = ScriptedAdapter()
    snapshot = await adapter.initialize_world(
        fixture.model_dump(mode="json", by_alias=True), seed=7
    )
    agent_keys = [agent.key for agent in fixture.agents]
    location_keys = {location.key for location in fixture.locations}
    assert set(snapshot.agents) == set(agent_keys)
    assert len(snapshot.agents) == 4
    assert set(snapshot.locations) == location_keys
    assert len(snapshot.locations) == len(fixture.locations)
    assert all(agent["location"] in location_keys for agent in snapshot.agents.values())
    assert not set(snapshot.agents) & {"kael", "barris", "marta"}

    obs = await adapter.get_observations(0, agent_ids=agent_keys)
    assert {o.agent_id for o in obs} == set(agent_keys)
    assert all(o.location_id in location_keys for o in obs)

    repo = GraphRepository(seeded)
    queue = EventQueue()
    _activate_all(queue, agent_keys)
    turn_runner = TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=MockInference([_wait(key) for key in agent_keys] * 3),
        gatekeeper=TransactionGatekeeper(repo, Writer(seeded)),
        executor=ActionExecutor(),
        context_builder=ContextBuilder(budget_tokens=2000),
        session_id=SESSION,
    )
    trace = TraceWriter(tmp_path / "trace.jsonl")
    engine = TickEngine(
        adapter=adapter,
        event_queue=queue,
        trace=trace,
        session_seed=7,
        agents=agent_keys,
        session_id=SESSION,
        repository=repo,
        writer=Writer(seeded),
        turn_runner=turn_runner,
    )
    try:
        reports = await engine.run(0, 1)
    finally:
        trace.close()

    assert len(reports) == 1
    report = reports[0]
    assert report.status == "COMMIT"
    assert report.cognitive_active == len(agent_keys)
    assert all(not turn.degraded for turn in report.agents), [
        (turn.agent_id, turn.fallback_reason) for turn in report.agents if turn.degraded
    ]
    assert {turn.agent_id for turn in report.agents} == set(agent_keys)

    for key in agent_keys:
        core = await repo.agent_core(key)
        assert core["agent"] is not None
        assert core["agent"]["key"] == key
        assert core["location"] is not None
        assert core["location"]["key"] in location_keys

    after = await adapter.get_world_snapshot()
    assert set(after.locations) == location_keys
