"""D45 integration: needs through the engine tick path against real Neo4j."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest

from socius_engine.domain import ObservationEvent
from socius_engine.graph import GraphRAGRetriever, GraphRepository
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
from socius_engine.telemetry import TraceWriter

AGENTS = ["kael", "barris", "marta"]
SESSION = "d45:test"


async def _agent_props(driver: Any, key: str) -> dict[str, Any]:
    async with driver.session() as session:
        record = await (
            await session.run("MATCH (a:Agent {key: $key}) RETURN properties(a) AS props", key=key)
        ).single()
    assert record is not None
    return dict(record["props"])


async def _count(driver: Any, query: str) -> int:
    async with driver.session() as session:
        record = await (await session.run(query)).single()
    assert record is not None
    return int(record[0])


async def _audit_keys(driver: Any) -> set[str]:
    async with driver.session() as session:
        result = await session.run("MATCH (t:_TurnAudit) RETURN t.turn_key AS k")
        return {str(record["k"]) async for record in result}


async def _graph_version(driver: Any) -> int:
    return int((await GraphRepository(driver).world_state())["graph_version"])


def _event(queue: EventQueue, agent: str, tick: int) -> None:
    queue.ingest(
        ObservationEvent(
            event_id=uuid4(),
            session_id=SESSION,
            tick_id=tick,
            occurred_at=datetime.now(UTC),
            kind="AGENT_SPEECH",
            source="adapter",
            actor_id=agent,
        )
    )


def _decision(agent: str, action: dict[str, Any], *, task_ref: dict[str, Any] | None = None) -> str:
    payload: dict[str, Any] = {
        "schema_version": "1.0",
        "decision_id": "00000000-0000-4000-8000-000000000001",
        "session_id": SESSION,
        "tick_id": 0,
        "agent_id": agent,
        "context_id": "00000000-0000-4000-8000-000000000002",
        "action": action,
        "rationale": "działanie",
    }
    if task_ref is not None:
        payload["task_ref"] = task_ref
    return json.dumps(payload, ensure_ascii=False)


def _wait(agent: str) -> str:
    return _decision(agent, {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"})


def _engine(
    driver: Any,
    responses: list[str],
    tmp_path: Path,
    *,
    name: str = "trace.jsonl",
    queue: EventQueue | None = None,
) -> tuple[TickEngine, GraphRepository, TraceWriter]:
    repo = GraphRepository(driver)
    runner = TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=MockInference(responses),
        gatekeeper=TransactionGatekeeper(repo, Writer(driver)),
        executor=ActionExecutor(),
        context_builder=ContextBuilder(budget_tokens=2000),
        session_id=SESSION,
    )
    trace = TraceWriter(tmp_path / name)
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=queue or EventQueue(),
        trace=trace,
        session_seed=42,
        agents=list(AGENTS),
        session_id=SESSION,
        repository=repo,
        writer=Writer(driver),
        turn_runner=runner,
    )
    return engine, repo, trace


async def test_first_tick_defaults_missing_needs_to_050(seeded, tmp_path):
    for agent in AGENTS:
        before = await _agent_props(seeded, agent)
        assert before.get("social") is None
        assert before.get("purpose") is None

    queue = EventQueue()
    _event(queue, "kael", 0)
    engine, repo, trace = _engine(seeded, [_wait("kael")], tmp_path, queue=queue)
    try:
        report = await engine.run_tick(0)
        rows = {str(row["agent"]): row for row in await repo.activation_signals(1)}
        ctx = await GraphRAGRetriever(repo).retrieve(
            "kael", 1, depth=1, allowed_visibility=("PUBLIC",)
        )
        built = ContextBuilder(budget_tokens=2000).build(ctx, agent_key="kael")
        agent_line = next(x for x in built.text.splitlines() if x.startswith("AGENT a:kael"))
    finally:
        trace.close()

    assert report.status == "COMMIT"
    assert report.graph_version_after == 4  # 1 S1 commit + 3 character commits
    assert engine.character_errors == []
    # D45-T3: the persisted needs render in the AGENT line after the existing fields.
    assert agent_line.endswith("|social=0.47|purpose=0.48|plec=male|wiek=42l|etap=adult")
    for agent in AGENTS:
        props = await _agent_props(seeded, agent)
        # Missing needs default to 0.5, then decay: social -0.03, purpose -0.02.
        assert props["social"] == pytest.approx(0.47)
        assert props["purpose"] == pytest.approx(0.48)
        assert rows[agent]["social"] == pytest.approx(0.47)
        assert rows[agent]["purpose"] == pytest.approx(0.48)


async def test_speak_to_updates_speaker_and_target_social(seeded, tmp_path):
    queue = EventQueue()
    _event(queue, "kael", 0)
    spoken = _decision(
        "kael",
        {
            "type": "SPEAK_TO",
            "target_agent_id": "a:barris",
            "dialogue": "Barris, porozmawiajmy.",
            "rationale": "rozmowa",
        },
    )
    engine, repo, trace = _engine(seeded, [spoken], tmp_path, queue=queue)
    try:
        report = await engine.run_tick(0)
        rows = {str(row["agent"]): row for row in await repo.activation_signals(1)}
    finally:
        trace.close()

    assert report.status == "COMMIT"
    assert all(not a.degraded for a in report.agents), [a.errors for a in report.agents]
    kael = await _agent_props(seeded, "kael")
    barris = await _agent_props(seeded, "barris")
    marta = await _agent_props(seeded, "marta")
    # Speaker and named target: 0.5 - 0.03 + 0.20 = 0.67; non-participant only decays.
    assert kael["social"] == pytest.approx(0.67)
    assert barris["social"] == pytest.approx(0.67)
    assert marta["social"] == pytest.approx(0.47)
    for props in (kael, barris, marta):
        assert props["purpose"] == pytest.approx(0.48)
    assert rows["kael"]["social"] == pytest.approx(0.67)
    assert rows["barris"]["social"] == pytest.approx(0.67)
    assert rows["marta"]["social"] == pytest.approx(0.47)
    assert rows["barris"]["purpose"] == pytest.approx(0.48)


async def test_begin_then_complete_task_updates_purpose(seeded, tmp_path):
    queue = EventQueue()
    _event(queue, "kael", 0)
    _event(queue, "kael", 1)
    begin = _decision(
        "kael",
        {"type": "BEGIN_TASK", "task_id": "t_seed_debt", "rationale": "zaczynam"},
        task_ref={"task_id": "t_seed_debt", "title": "dług", "status": "open"},
    )
    complete = _decision(
        "kael",
        {
            "type": "COMPLETE_TASK",
            "task_id": "t_seed_debt",
            "outcome": "PARTIAL",
            "rationale": "częściowo",
        },
        task_ref={"task_id": "t_seed_debt", "title": "dług", "status": "in_progress"},
    )
    engine, _, trace = _engine(seeded, [begin, complete], tmp_path, queue=queue)
    try:
        reports = await engine.run(0, 2)
    finally:
        trace.close()

    assert [r.status for r in reports] == ["COMMIT", "COMMIT"]
    assert engine.character_errors == []
    kael = await _agent_props(seeded, "kael")
    # tick 0 BEGIN_TASK: 0.5 - 0.02 + 0.15 = 0.63; tick 1 COMPLETE_TASK: 0.63 - 0.02 + 0.30 = 0.91.
    assert kael["purpose"] == pytest.approx(0.91)
    assert kael["social"] == pytest.approx(0.44)  # decays 0.03 on each of two ticks
    barris = await _agent_props(seeded, "barris")
    assert barris["purpose"] == pytest.approx(0.46)
    assert barris["social"] == pytest.approx(0.44)


async def test_one_character_turn_per_agent_and_replay_writes_nothing(seeded, tmp_path):
    queue = EventQueue()
    _event(queue, "kael", 0)
    engine, _, trace = _engine(seeded, [_wait("kael")], tmp_path, queue=queue)
    try:
        first = await engine.run_tick(0)
        assert first.status == "COMMIT"
        assert first.graph_version_after == 4

        audits = await _audit_keys(seeded)
        for agent in AGENTS:
            assert f"{SESSION}:char:0:{agent}" in audits
        assert sum(1 for key in audits if f"{SESSION}:char:0:" in key) == len(AGENTS)

        props_before = {agent: await _agent_props(seeded, agent) for agent in AGENTS}
        gv_before = await _graph_version(seeded)
        events_before = await _count(seeded, "MATCH (e:Event) RETURN count(e)")

        second = await engine.run_tick(0)
        assert second.status == "COMMIT"
        assert await _graph_version(seeded) == gv_before
        assert await _audit_keys(seeded) == audits
        assert await _count(seeded, "MATCH (e:Event) RETURN count(e)") == events_before
        for agent in AGENTS:
            assert await _agent_props(seeded, agent) == props_before[agent]
        assert engine.character_errors == []
    finally:
        trace.close()
