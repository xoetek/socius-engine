"""D47 integration: narrator TASK_CREATION writes through the gatekeeper at tick barrier.

Covers T1 (a real narrator task node with ``created_by='narrator'``, ASSIGNED_TO edge, no
Event/Fact, narrator cap refusal, planner cap unaffected) and T2 (S2 barrier commit before the
planner's strict commit; no planner race).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from socius_engine.domain import WorldFixture
from socius_engine.graph import GraphRepository, load_fixture
from socius_engine.graph.maintenance import reset_world
from socius_engine.graph.writer import Writer
from socius_engine.inference import MockInference
from socius_engine.orchestrator import EventQueue, MemorySynthesizer, TickEngine
from socius_engine.orchestrator.gatekeeper import (
    S2_LEASE_OWNER,
    S2_TURN_NAMESPACE,
    TransactionGatekeeper,
)
from socius_engine.simulation import ScriptedAdapter
from socius_engine.telemetry import TraceWriter

WORLD = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"
AGENTS = ["kael", "barris", "marta"]
SESSION = "d47:test"


def _proposal(
    *,
    kind: str = "TASK_CREATION",
    summary: str = "Narrator planuje zadanie.",
    payload: dict[str, Any] | None = None,
    tick: int = 0,
) -> str:
    data: dict[str, Any] = {"kind": kind, "summary": summary, "scope": "AGENT"}
    if payload is not None:
        data["payload"] = payload
    return json.dumps(data, ensure_ascii=False)


def _task_payload(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "title": "Przygotuj wieczerzę w karczmie",
        "assignee": "kael",
        "priority": 7,
        "due_tick": 5,
    }
    payload.update(overrides)
    return payload


async def _initialise_adapter(adapter: ScriptedAdapter, fixture: WorldFixture) -> None:
    await adapter.initialize_world(fixture.model_dump(mode="json", by_alias=True), seed=42)


def _synth(driver: Any, responses: list[str], *, every_n_ticks: int = 10) -> MemorySynthesizer:
    repo = GraphRepository(driver)
    writer = Writer(driver)
    return MemorySynthesizer(
        repository=repo,
        gatekeeper=TransactionGatekeeper(
            repo,
            writer,
            lease_owner=S2_LEASE_OWNER,
            turn_namespace=S2_TURN_NAMESPACE,
        ),
        inference=MockInference(responses),
        session_id=SESSION,
        every_n_ticks=every_n_ticks,
    )


async def _count(driver: Any, query: str, **params: Any) -> int:
    async with driver.session() as session:
        record = await (await session.run(query, **params)).single()
    assert record is not None
    return int(record[0])


async def _rows(driver: Any, query: str, **params: Any) -> list[dict[str, Any]]:
    async with driver.session() as session:
        result = await session.run(query, **params)
        return [dict(record) async for record in result]


async def _graph_version(driver: Any) -> int:
    return int((await GraphRepository(driver).world_state())["graph_version"])


async def _task(driver: Any, key: str) -> dict[str, Any] | None:
    rows = await _rows(
        driver,
        "MATCH (t:Entity:Task {key: $key}) RETURN properties(t) AS props",
        key=key,
    )
    return dict(rows[0]["props"]) if rows else None


async def test_narrator_task_creation_writes_task_assigned_edge_and_no_event_or_fact(seeded):
    gv_before = await _graph_version(seeded)
    events_before = await _count(seeded, "MATCH (e:Event) RETURN count(e)")
    facts_before = await _count(seeded, "MATCH (f:Fact) RETURN count(f)")
    audits_before = await _count(seeded, "MATCH (t:_TurnAudit) RETURN count(t)")

    synth = _synth(seeded, [_proposal(payload=_task_payload(), tick=0)])
    staged = await synth.run(0, agent_key="kael")
    assert staged is not None and staged.kind == "TASK_CREATION"
    # Staging writes nothing; the commit waits for the tick barrier.
    assert await _graph_version(seeded) == gv_before
    assert await _task(seeded, "narrator:0:kael") is None

    committed = await synth.commit_staged()
    assert committed is not None
    assert synth.rejected == [] and synth.errors == []
    assert synth.last_outcome is not None and synth.last_outcome.replayed is False
    assert await _graph_version(seeded) == gv_before + 1
    assert await _count(seeded, "MATCH (e:Event) RETURN count(e)") == events_before
    assert await _count(seeded, "MATCH (f:Fact) RETURN count(f)") == facts_before
    assert await _count(seeded, "MATCH (t:_TurnAudit) RETURN count(t)") == audits_before + 1

    task = await _task(seeded, "narrator:0:kael")
    assert task is not None
    assert task["created_by"] == "narrator"
    assert task["source"] == "system"
    assert task["title"] == "Przygotuj wieczerzę w karczmie"
    assert task["priority"] == 7
    assert task["due_tick"] == 5
    assert task["assignee_key"] == "kael"
    assert task["status"] == "open"
    assert task["created_tick"] == 0
    assert task["id"] == "task_narrator:0:kael"

    edges = await _rows(
        seeded,
        "MATCH (a:Entity:Agent {key: 'kael'})-[r:ASSIGNED_TO]->(t:Entity:Task {key: $key}) "
        "RETURN properties(r) AS props",
        key="narrator:0:kael",
    )
    assert len(edges) == 1
    assert edges[0]["props"]["role"] == "assignee"
    assert edges[0]["props"].get("valid_to_tick") is None

    open_tasks = await GraphRepository(seeded).open_tasks("kael")
    row = next(task for task in open_tasks if task["key"] == "narrator:0:kael")
    assert row["created_by"] == "narrator"

    audits = await _rows(
        seeded,
        "MATCH (t:_TurnAudit) WHERE t.turn_key = $turn RETURN t.turn_key AS key",
        turn=f"{SESSION}:{S2_TURN_NAMESPACE}:0:kael",
    )
    assert len(audits) == 1
    for check in ("C07_duplicate_open_edges", "C08_assignment_mismatch"):
        assert await GraphRepository(seeded).run_check(check) == [], check


async def test_narrator_cap_is_one_open_task_per_agent_and_second_is_refused(seeded):
    first = _synth(seeded, [_proposal(payload=_task_payload(), tick=0)])
    assert await first.run(0, agent_key="kael") is not None
    assert await first.commit_staged() is not None
    task_before = await _task(seeded, "narrator:0:kael")
    gv_before = await _graph_version(seeded)

    # Same assignee again: at most one open narrator task per agent.
    second = _synth(
        seeded,
        [
            _proposal(
                payload=_task_payload(title="Drugie zadanie", due_tick=6),
                tick=1,
            )
        ],
    )
    assert await second.run(1, agent_key="kael") is None
    assert second.rejected == ["E_TASK_CAP_EXCEEDED"]
    assert await second.commit_staged() is None
    assert await _graph_version(seeded) == gv_before
    assert await _task(seeded, "narrator:0:kael") == task_before
    assert await _task(seeded, "narrator:1:kael") is None

    # Another assignee still has their own narrator allowance.
    other = _synth(
        seeded,
        [
            _proposal(
                payload=_task_payload(title="Zadanie dla Barrisa", assignee="barris", due_tick=6),
                tick=1,
            )
        ],
    )
    assert await other.run(1, agent_key="kael") is not None
    assert await other.commit_staged() is not None
    assert (await _task(seeded, "narrator:1:barris"))["created_by"] == "narrator"


async def test_planner_cap_is_unaffected_by_an_open_narrator_task(seeded, tmp_path: Path):
    # Seed 1 day 1 plans all three agents; an open narrator task for kael must not consume the
    # planner's two-open-task allowance (the caps count the stored created_by separately).
    await reset_world(seeded)
    fixture = json.loads(WORLD.read_text(encoding="utf-8"))
    await load_fixture(seeded, WorldFixture.model_validate(fixture))

    synth = _synth(seeded, [_proposal(payload=_task_payload(), tick=0)])
    assert await synth.run(0, agent_key="kael") is not None
    assert await synth.commit_staged() is not None
    assert await _task(seeded, "narrator:0:kael") is not None

    adapter = ScriptedAdapter()
    await _initialise_adapter(adapter, WorldFixture.model_validate(fixture))
    trace = TraceWriter(tmp_path / "planner-trace.jsonl")
    engine = TickEngine(
        adapter=adapter,
        event_queue=EventQueue(),
        trace=trace,
        session_seed=1,
        agents=list(AGENTS),
        session_id=SESSION,
        repository=GraphRepository(seeded),
        writer=Writer(seeded),
        enable_planner=True,
    )
    try:
        report = await engine.run_tick(0)
    finally:
        trace.close()
    assert report.status == "COMMIT"
    assert engine.planner_errors == []
    rows = await _rows(
        seeded,
        "MATCH (t:Task) WHERE t.created_by = 'planner' RETURN t.key AS key ORDER BY t.key",
    )
    assert [row["key"] for row in rows] == [
        "daily:1:barris:0",
        "daily:1:kael:0",
        "daily:1:marta:0",
    ]
    assert await _task(seeded, "narrator:0:kael") is not None


async def test_staged_s2_commits_before_the_strict_planner_commit(seeded, tmp_path: Path):
    # D47-T2 regression: the staged S2 reflection commits at tick 20's barrier before the day
    # planner runs, so the planner's strict_graph_version commit is fresh and does not lose a
    # race to a trailing S2 write.
    await reset_world(seeded)
    fixture = json.loads(WORLD.read_text(encoding="utf-8"))
    await load_fixture(seeded, WorldFixture.model_validate(fixture))

    synth = _synth(
        seeded,
        [
            _proposal(
                kind="REFLECTION",
                summary="Kael widzi barwny rynek.",
                tick=19,
            )
        ],
        every_n_ticks=100,
    )
    staged = await synth.run(19, agent_key="kael")
    assert staged is not None
    gv_before = await _graph_version(seeded)
    assert await _count(seeded, "MATCH (e:Event {kind: 'reflection'}) RETURN count(e)") == 0

    adapter = ScriptedAdapter()
    await _initialise_adapter(adapter, WorldFixture.model_validate(fixture))
    trace = TraceWriter(tmp_path / "planner-race-trace.jsonl")
    engine = TickEngine(
        adapter=adapter,
        event_queue=EventQueue(),
        trace=trace,
        session_seed=42,
        agents=list(AGENTS),
        session_id=SESSION,
        repository=GraphRepository(seeded),
        writer=Writer(seeded),
        synthesizer=synth,
        enable_planner=True,
    )
    try:
        report = await engine.run_tick(20)
    finally:
        trace.close()

    assert report.status == "COMMIT"
    assert synth.rejected == [] and synth.errors == []
    assert engine.planner_errors == []
    assert report.graph_version_before == gv_before + 1  # S2 committed first at the barrier
    # S2 commit (1) + planner commit (1) + 3 D39 character commits = 5.
    assert report.graph_version_after == gv_before + 5
    assert await _count(seeded, "MATCH (e:Event {kind: 'reflection'}) RETURN count(e)") == 1
    planner_rows = await _rows(
        seeded,
        "MATCH (t:Task) WHERE t.created_by = 'planner' RETURN t.key AS key ORDER BY t.key",
    )
    assert planner_rows, "planner must still commit its day plan after the S2 barrier commit"
