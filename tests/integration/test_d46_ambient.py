"""D46-T2 integration: ambient beat cadence, deterministic pick, replay and no wake."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from socius_engine.domain import ActivationPlan, AmbientBeat, WorldFixture
from socius_engine.graph import GraphRepository
from socius_engine.graph.writer import Writer
from socius_engine.orchestrator import EventQueue, TickEngine
from socius_engine.orchestrator.activation import AgentSignals
from socius_engine.simulation import NullAdapter, derive_seed, make_rng
from socius_engine.telemetry import TraceWriter

AGENTS = ["kael", "barris", "marta"]
SESSION = "d46:ambient-it"
BEATS = [
    AmbientBeat(text="Deszcz pada nad karczmą.", location="karczma"),
    AmbientBeat(text="Kupcy wołają na rynku.", location="rynek"),
]


class _RecordingScheduler:
    """Minimal ActivationScheduler lookalike wrapper capturing plans + events."""

    def __init__(self) -> None:
        from socius_engine.orchestrator import ActivationScheduler

        self._inner = ActivationScheduler()
        self.plans: list[ActivationPlan] = []
        self.seen_events: list[tuple[Any, ...]] = []

    def activate(
        self,
        agents: Sequence[str],
        states: Mapping[str, Any] | None,
        events: Sequence[Any],
        tick: int,
        signals: Mapping[str, AgentSignals] | None = None,
    ) -> ActivationPlan:
        plan = self._inner.activate(agents, states, events, tick, signals=signals)
        self.plans.append(plan)
        self.seen_events.append(tuple(events))
        return plan

    def fail_closed_plan(self, agents: Sequence[str], states: Any = None) -> ActivationPlan:
        return self._inner.fail_closed_plan(agents, states)


def _engine(
    driver: Any,
    tmp_path: Path,
    *,
    beats: list[AmbientBeat],
    scheduler: Any = None,
    name: str = "trace.jsonl",
) -> tuple[TickEngine, GraphRepository]:
    repo = GraphRepository(driver)
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=TraceWriter(tmp_path / name),
        session_seed=42,
        agents=list(AGENTS),
        session_id=SESSION,
        scheduler=scheduler,
        repository=repo,
        writer=Writer(driver),
        ambient_beats=beats,
        enable_planner=False,
    )
    return engine, repo


async def _scalar(driver: Any, query: str, **params: Any) -> int:
    async with driver.session() as session:
        record = await (await session.run(query, **params)).single()
    assert record is not None
    return int(record[0])


async def _rows(driver: Any, query: str, **params: Any) -> list[dict[str, Any]]:
    async with driver.session() as session:
        result = await session.run(query, **params)
        return [dict(record) async for record in result]


async def _ambient_events(driver: Any) -> list[dict[str, Any]]:
    return await _rows(
        driver,
        "MATCH (e:Event {kind: 'ambient'}) "
        "OPTIONAL MATCH (e)-[:OCCURRED_AT]->(l:Location) "
        "RETURN properties(e) AS props, collect(DISTINCT l.key) AS locations",
    )


async def test_ambient_commits_on_cadence_with_deterministic_pick_no_actor_and_no_wake(
    seeded, tmp_path: Path
):
    scheduler = _RecordingScheduler()
    engine, repo = _engine(seeded, tmp_path, beats=BEATS, scheduler=scheduler)
    try:
        reports = [await engine.run_tick(tick) for tick in range(6)]
    finally:
        engine.trace.close()

    assert [r.status for r in reports] == ["COMMIT"] * 6
    assert engine.ambient_errors == []
    rows = await _ambient_events(seeded)
    assert len(rows) == 1
    props = rows[0]["props"]
    expected = make_rng(derive_seed(42, 2, "ambient")).choice(BEATS)
    assert props["key"] == "ambient:2"
    assert props["tick"] == 2
    assert props["kind"] == "ambient"
    assert props["visibility"] == "PUBLIC"
    assert props["source"] == "world"
    assert props["summary"] == expected.text
    assert props["location_key"] == expected.location
    assert rows[0]["locations"] == [expected.location]
    assert "actor_key" not in props
    assert (
        await _scalar(
            seeded,
            "MATCH (e:Event {key: 'ambient:2'})<-[r:PARTICIPATED_IN]-() RETURN count(r)",
        )
        == 0
    )

    # Ambient delivery does not enqueue a stimulus and does not wake anyone on tick 2.
    assert scheduler.seen_events[2] == ()
    assert "event" not in str(scheduler.plans[2].reasons)
    assert scheduler.plans[2].active == ()

    # Replaying the same tick is a no-op: the ambient key + deterministic turn id replay.
    gv_before = await _scalar(seeded, "MATCH (w:_WorldState {key:'world'}) RETURN w.graph_version")
    audits_before = await _scalar(seeded, "MATCH (t:_TurnAudit) RETURN count(t)")
    engine2, _repo2 = _engine(seeded, tmp_path, beats=BEATS, name="replay.jsonl")
    try:
        replay = await engine2.run_tick(2)
    finally:
        engine2.trace.close()
    assert replay.status == "COMMIT"
    assert engine2.ambient_errors == []
    assert (
        await _scalar(seeded, "MATCH (w:_WorldState {key:'world'}) RETURN w.graph_version")
        == gv_before
    )
    assert await _scalar(seeded, "MATCH (t:_TurnAudit) RETURN count(t)") == audits_before
    assert len(await _ambient_events(seeded)) == 1
    assert await repo.world_state() is not None


async def test_empty_ambient_list_emits_nothing(seeded, tmp_path: Path):
    engine, _repo = _engine(seeded, tmp_path, beats=[])
    try:
        report = await engine.run_tick(2)
    finally:
        engine.trace.close()

    assert report.status == "COMMIT"
    assert engine.ambient_errors == []
    assert await _ambient_events(seeded) == []
    # Only the three character commits happened on tick 2.
    assert report.graph_version_before == 0
    assert report.graph_version_after == 3


async def test_default_demo_fixture_emits_a_stored_ambient_beat_on_cadence(seeded, tmp_path: Path):
    raw = json.loads(
        (Path(__file__).resolve().parents[2] / "world" / "demo_v1.json").read_text(encoding="utf-8")
    )
    fixture = WorldFixture.model_validate(raw)
    repo = GraphRepository(seeded)
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=TraceWriter(tmp_path / "tracked.jsonl"),
        session_seed=42,
        agents=[agent.key for agent in fixture.agents],
        session_id=SESSION,
        repository=repo,
        writer=Writer(seeded),
        enable_planner=False,
    )
    try:
        report = await engine.run_tick(2)
    finally:
        engine.trace.close()

    assert report.status == "COMMIT"
    assert engine.ambient_errors == []
    expected = make_rng(derive_seed(42, 2, "ambient")).choice(tuple(fixture.ambient_beats))
    rows = await _ambient_events(seeded)
    assert len(rows) == 1
    assert rows[0]["props"]["key"] == "ambient:2"
    assert rows[0]["props"]["summary"] == expected.text
    assert rows[0]["locations"] == [expected.location]
    assert (
        await _scalar(
            seeded,
            "MATCH (e:Event {key: 'ambient:2'})<-[r:PARTICIPATED_IN]-() RETURN count(r)",
        )
        == 0
    )


async def test_unknown_ambient_location_is_typed_rejection_not_a_write(seeded, tmp_path: Path):
    engine, _repo = _engine(
        seeded,
        tmp_path,
        beats=[AmbientBeat(text="Duch w pustce.", location="rynek")],
    )
    try:
        # Delete rynek only for this check: the beat's Location MATCH finds nothing.
        async with seeded.session() as session:
            await session.run("MATCH (l:Location {key: 'rynek'}) DETACH DELETE l")
        report = await engine.run_tick(2)
    finally:
        engine.trace.close()

    assert report.status == "COMMIT"
    assert engine.ambient_errors and "E_REF_UNKNOWN_NODE" in engine.ambient_errors[0]
    assert await _ambient_events(seeded) == []
