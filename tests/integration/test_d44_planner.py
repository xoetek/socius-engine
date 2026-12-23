"""D44 integration: T15 create_task and day-boundary planner against real Neo4j.

Covers T3 (``create_task`` action creates the Task with the A3 fields + ``ASSIGNED_TO`` edge,
typed refusals leave the graph untouched, re-running writes no duplicate, consistency stays
green) and T4 (day-boundary planner commits one engine-initiated turn per boundary, respects
cap/free and seeded tasks, non-boundary ticks create none, replay is a no-op, graph_version
increases by exactly the planner commits, repo-backed determinism).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from socius_engine.domain import (
    ErrorCode,
    TurnRejected,
    ValidatedAction,
    ValidatedTurn,
    WorldFixture,
)
from socius_engine.domain.day_clock import plan_daily_task
from socius_engine.graph import GraphRepository, load_fixture
from socius_engine.graph.maintenance import reset_world
from socius_engine.graph.writer import Writer
from socius_engine.orchestrator import EventQueue, TickEngine
from socius_engine.orchestrator.tick_engine import PLANNER_TURN_NAMESPACE
from socius_engine.simulation import ScriptedAdapter
from socius_engine.telemetry import TraceWriter

WORLD = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"
AGENTS = ["kael", "barris", "marta"]
SESSION = "d44:test"


def _fixture() -> WorldFixture:
    return WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))


async def _reseed(driver: Any) -> None:
    await reset_world(driver)
    await load_fixture(driver, _fixture())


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


async def _assigned_edges(driver: Any, key: str) -> list[dict[str, Any]]:
    return await _rows(
        driver,
        "MATCH (a:Entity:Agent)-[r:ASSIGNED_TO]->(t:Entity:Task {key: $key}) "
        "RETURN a.key AS agent, properties(r) AS props",
        key=key,
    )


def _create_action(**overrides: Any) -> ValidatedAction:
    params: dict[str, Any] = {
        "task_key": "daily:1:kael:0",
        "assignee": "kael",
        "title": "Porozmawiaj z barris",
        "priority": 5,
        "due_tick": 19,
        "created_by": "planner",
        "source": "system",
    }
    params.update(overrides)
    return ValidatedAction(kind="create_task", params=params)


def _turn(
    *,
    turn_id: str,
    tick: int,
    gv: int,
    actions: tuple[ValidatedAction, ...],
) -> ValidatedTurn:
    return ValidatedTurn(
        turn_id=turn_id,
        session_id=SESSION,
        tick=tick,
        agent_key="planner",
        graph_version=gv,
        actions=actions,
    )


def _engine(
    driver: Any,
    tmp_path: Path,
    *,
    seed: int = 42,
    name: str = "trace.jsonl",
    enable_planner: bool = True,
) -> tuple[TickEngine, TraceWriter]:
    repo = GraphRepository(driver)
    writer = Writer(driver)
    trace = TraceWriter(tmp_path / name)
    engine = TickEngine(
        adapter=ScriptedAdapter(),
        event_queue=EventQueue(),
        trace=trace,
        session_seed=seed,
        agents=list(AGENTS),
        session_id=SESSION,
        repository=repo,
        writer=writer,
        enable_planner=enable_planner,
    )
    return engine, trace


async def _initialise_adapter(adapter: ScriptedAdapter, fixture: WorldFixture) -> None:
    await adapter.initialize_world(fixture.model_dump(mode="json", by_alias=True), seed=42)


# -- D44-T3: T15 create_task against real Neo4j -------------------------------


async def test_t15_create_task_writes_fields_assigned_edge_and_no_event_or_fact(seeded):
    writer = Writer(seeded)
    repo = GraphRepository(seeded)
    gv = await _graph_version(seeded)
    events_before = await _count(seeded, "MATCH (e:Event) RETURN count(e)")
    facts_before = await _count(seeded, "MATCH (f:Fact) RETURN count(f)")

    turn = _turn(turn_id="d44:t15:create", tick=5, gv=gv, actions=(_create_action(),))
    outcome = await writer.commit_turn(turn, lease_owner="planner-worker")
    assert outcome.replayed is False
    assert await _graph_version(seeded) == gv + 1

    task = await _task(seeded, "daily:1:kael:0")
    assert task is not None
    assert task["label"] == "Task"
    assert task["title"] == "Porozmawiaj z barris"
    assert task["status"] == "open"
    assert task["priority"] == 5
    assert task["assignee_key"] == "kael"
    assert task["created_by"] == "planner"
    assert task["due_tick"] == 19
    assert task["progress"] == 0.0
    assert task["created_tick"] == 5
    assert task["updated_tick"] == 5
    assert task["version"] == 1
    assert task["visibility"] == "PUBLIC"
    assert task["source"] == "system"
    assert task["id"] == "task_daily:1:kael:0"

    edges = await _assigned_edges(seeded, "daily:1:kael:0")
    assert len(edges) == 1
    assert edges[0]["agent"] == "kael"
    props = edges[0]["props"]
    assert props["role"] == "assignee"
    assert props["assigned_tick"] == 5
    assert props["valid_from_tick"] == 5
    assert props.get("valid_to_tick") is None
    assert props["source"] == "system"

    assert await _count(seeded, "MATCH (e:Event) RETURN count(e)") == events_before
    assert await _count(seeded, "MATCH (f:Fact) RETURN count(f)") == facts_before

    # Replaying the same turn is a no-op; a fresh turn with the same key creates no duplicate.
    replay = await writer.commit_turn(
        _turn(turn_id="d44:t15:create", tick=5, gv=gv + 1, actions=(_create_action(),)),
        lease_owner="planner-worker",
    )
    assert replay.replayed is True
    assert await _graph_version(seeded) == gv + 1
    await writer.commit_turn(
        _turn(turn_id="d44:t15:create-again", tick=5, gv=gv + 1, actions=(_create_action(),)),
        lease_owner="planner-worker",
    )
    assert (
        await _count(seeded, "MATCH (t:Task {key: $key}) RETURN count(t)", key="daily:1:kael:0")
        == 1
    )
    assert len(await _assigned_edges(seeded, "daily:1:kael:0")) == 1

    # Open task read sees the created task; consistency stays green (C07/C08/C01/C05).
    open_tasks = await repo.open_tasks("kael")
    created = next(t for t in open_tasks if t["key"] == "daily:1:kael:0")
    assert created["title"] == "Porozmawiaj z barris"
    assert created["priority"] == 5
    assert created["due_tick"] == 19

    await writer.seal_tick(5)
    for check in (
        "C01_dangling_refs",
        "C05_location_cardinality",
        "C07_duplicate_open_edges",
        "C08_assignment_mismatch",
    ):
        assert await repo.run_check(check) == [], check


async def test_t15_invalid_params_and_unknown_assignee_are_typed_and_write_nothing(seeded):
    writer = Writer(seeded)
    gv = await _graph_version(seeded)
    tasks_before = await _count(seeded, "MATCH (t:Task) RETURN count(t)")

    missing = ValidatedAction(
        kind="create_task",
        params={
            "task_key": "daily:1:kael:0",
            "assignee": "kael",
            "priority": 5,
            "due_tick": 19,
        },
    )
    with pytest.raises(TurnRejected) as exc:
        await writer.commit_turn(
            _turn(turn_id="d44:t15:missing", tick=5, gv=gv, actions=(missing,)),
            lease_owner="planner-worker",
        )
    assert exc.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD
    assert await _graph_version(seeded) == gv

    bad = _create_action(task_key="BAD KEY")
    with pytest.raises(TurnRejected) as exc:
        await writer.commit_turn(
            _turn(turn_id="d44:t15:bad", tick=5, gv=gv, actions=(bad,)),
            lease_owner="planner-worker",
        )
    assert exc.value.code is ErrorCode.E_SCHEMA_TYPE
    assert await _graph_version(seeded) == gv

    unknown = _create_action(assignee="ghost")
    with pytest.raises(TurnRejected) as exc:
        await writer.commit_turn(
            _turn(turn_id="d44:t15:ghost", tick=5, gv=gv, actions=(unknown,)),
            lease_owner="planner-worker",
        )
    assert exc.value.code is ErrorCode.E_REF_UNKNOWN_AGENT
    assert await _graph_version(seeded) == gv
    assert await _count(seeded, "MATCH (t:Task) RETURN count(t)") == tasks_before


# -- D44-T4: day-boundary planner hook against real Neo4j ---------------------


@pytest.mark.parametrize("tick", [0, 20, 40])
async def test_day_boundary_creates_tasks_and_graph_version_increases_by_planner_commits(
    seeded, tmp_path: Path, tick: int
):
    fixture = _fixture()
    await _reseed(seeded)
    adapter = ScriptedAdapter()
    await _initialise_adapter(adapter, fixture)
    engine, trace = _engine(seeded, tmp_path, seed=42, name=f"tick-{tick}.jsonl")
    engine.adapter = adapter
    gv_before = await _graph_version(seeded)
    try:
        report = await engine.run_tick(tick)
    finally:
        trace.close()

    assert report.status == "COMMIT"
    assert engine.planner_errors == []
    assert report.graph_version_before == gv_before
    # 1 planner commit (with two create_task actions) + 3 D39 character commits; no S1 runner.
    assert report.graph_version_after == gv_before + 4

    day = tick // 20 + 1
    # D80: the demo fixture snapshot carries display names beside the keys, so planner titles
    # speak names while ``plan.target`` stays the raw key.
    names = {
        "kael": "Kael",
        "barris": "Barris",
        "marta": "Marta",
        "karczma": "Karczma",
        "rynek": "Rynek",
    }
    refs = {
        "agents": [{"key": key, "name": names[key]} for key in AGENTS],
        "locations": [{"key": key, "name": names[key]} for key in ("karczma", "rynek")],
    }
    expected = [
        plan
        for agent in sorted(AGENTS)
        if (plan := plan_daily_task(42, day, agent, refs)) is not None
    ]
    rows = await _rows(
        seeded,
        "MATCH (t:Task) WHERE t.created_by = 'planner' "
        "RETURN t.key AS key, properties(t) AS props ORDER BY t.key",
    )
    assert [row["key"] for row in rows] == [plan.task_key for plan in expected]
    by_key = {plan.task_key: plan for plan in expected}
    for row in rows:
        props = row["props"]
        plan = by_key[row["key"]]
        assert props["status"] == "open"
        assert props["priority"] == 5
        assert props["due_tick"] == day * 20 - 1 == plan.due_tick
        assert props["created_tick"] == tick
        assert props["updated_tick"] == tick
        assert props["version"] == 1
        assert props["assignee_key"] == plan.assignee
        assert props["title"] == plan.title
        if plan.archetype == "talk":
            assert plan.target in AGENTS and plan.target != plan.assignee
            assert props["title"] == f"Porozmawiaj z {names[plan.target]}"
        else:
            assert plan.target in {"karczma", "rynek"}
            assert props["title"] == f"Odwiedź {names[plan.target]}"
        assigned = await _assigned_edges(seeded, row["key"])
        assert len(assigned) == 1
        assert assigned[0]["agent"] == props["assignee_key"]
        assert assigned[0]["props"].get("valid_to_tick") is None

    audits = await _rows(
        seeded,
        "MATCH (t:_TurnAudit) WHERE t.turn_key = $turn RETURN t.turn_key AS key",
        turn=f"{SESSION}:{PLANNER_TURN_NAMESPACE}:{tick}:planner",
    )
    assert len(audits) == 1

    # Repo-backed consistency stays green after planner-created tasks.
    for check in ("C07_duplicate_open_edges", "C08_assignment_mismatch"):
        assert await GraphRepository(seeded).run_check(check) == [], check


async def test_planner_disabled_and_non_boundary_ticks_behave_as_before(seeded, tmp_path: Path):
    fixture = _fixture()
    await _reseed(seeded)
    adapter = ScriptedAdapter()
    await _initialise_adapter(adapter, fixture)
    engine, trace = _engine(seeded, tmp_path, seed=42, name="disabled.jsonl", enable_planner=False)
    engine.adapter = adapter
    try:
        report = await engine.run_tick(0)
    finally:
        trace.close()
    assert report.status == "COMMIT"
    assert (
        await _count(seeded, "MATCH (t:Task) WHERE t.created_by = 'planner' RETURN count(t)") == 0
    )
    # Only the 3 D39 character commits happen without the planner.
    assert report.graph_version_after == 3

    await _reseed(seeded)
    adapter = ScriptedAdapter()
    await _initialise_adapter(adapter, fixture)
    engine1, trace1 = _engine(seeded, tmp_path, seed=42, name="non-boundary.jsonl")
    engine1.adapter = adapter
    try:
        report1 = await engine1.run_tick(1)
    finally:
        trace1.close()
    assert report1.status == "COMMIT"
    assert report1.graph_version_after == 3
    assert (
        await _count(seeded, "MATCH (t:Task) WHERE t.created_by = 'planner' RETURN count(t)") == 0
    )


async def test_planner_seeded_tasks_do_not_count_and_cap_holds(seeded, tmp_path: Path):
    fixture = _fixture()
    await _reseed(seeded)
    adapter = ScriptedAdapter()
    await _initialise_adapter(adapter, fixture)
    # Seed 1 day 1 plans kael (visit), barris (talk), marta (talk) even though kael and marta
    # already have open world_init tasks; those seeded tasks must not count against the cap.
    engine, trace = _engine(seeded, tmp_path, seed=1, name="seed1.jsonl")
    engine.adapter = adapter
    try:
        report = await engine.run_tick(0)
    finally:
        trace.close()
    assert report.status == "COMMIT"
    rows = await _rows(
        seeded,
        "MATCH (t:Task) WHERE t.created_by = 'planner' RETURN t.key AS key ORDER BY t.key",
    )
    assert [row["key"] for row in rows] == [
        "daily:1:barris:0",
        "daily:1:kael:0",
        "daily:1:marta:0",
    ]

    # With two open planner tasks already on marta, the cap skips her new day-2 plan.
    await _reseed(seeded)
    writer = Writer(seeded)
    gv = await _graph_version(seeded)
    await writer.commit_turn(
        _turn(
            turn_id="d44:t15:cap",
            tick=0,
            gv=gv,
            actions=(
                _create_action(task_key="daily:1:marta:0", assignee="marta", due_tick=19),
                _create_action(task_key="daily:1:marta:1", assignee="marta", due_tick=19),
            ),
        ),
        lease_owner="planner-worker",
    )
    adapter = ScriptedAdapter()
    await _initialise_adapter(adapter, fixture)
    engine2, trace2 = _engine(seeded, tmp_path, seed=42, name="cap.jsonl")
    engine2.adapter = adapter
    try:
        report2 = await engine2.run_tick(20)
    finally:
        trace2.close()
    assert report2.status == "COMMIT"
    keys = [
        row["key"]
        for row in await _rows(
            seeded,
            "MATCH (t:Task) WHERE t.created_by = 'planner' AND t.key STARTS WITH 'daily:2:' "
            "RETURN t.key AS key ORDER BY t.key",
        )
    ]
    # day 2 seed 42: kael visit, barris free, marta visit -> marta capped, only kael planned.
    assert keys == ["daily:2:kael:0"]


async def test_replay_same_boundary_tick_writes_nothing_new(seeded, tmp_path: Path):
    fixture = _fixture()
    await _reseed(seeded)
    adapter = ScriptedAdapter()
    await _initialise_adapter(adapter, fixture)
    engine, trace = _engine(seeded, tmp_path, seed=42, name="replay.jsonl")
    engine.adapter = adapter
    try:
        first = await engine.run_tick(0)
        assert first.graph_version_after == 4
        props_before = await _task(seeded, "daily:1:barris:0")
        edges_before = await _assigned_edges(seeded, "daily:1:barris:0")
        audits_before = await _count(seeded, "MATCH (t:_TurnAudit) RETURN count(t)")
        tasks_before = await _count(seeded, "MATCH (t:Task) RETURN count(t)")
        gv_before = await _graph_version(seeded)

        second = await engine.run_tick(0)
    finally:
        trace.close()

    assert second.status == "COMMIT"
    assert engine.planner_errors == []
    assert await _graph_version(seeded) == gv_before
    assert await _count(seeded, "MATCH (t:_TurnAudit) RETURN count(t)") == audits_before
    assert await _count(seeded, "MATCH (t:Task) RETURN count(t)") == tasks_before
    assert await _task(seeded, "daily:1:barris:0") == props_before
    assert await _assigned_edges(seeded, "daily:1:barris:0") == edges_before


async def test_repo_backed_planner_determinism_across_reseeds(seeded, tmp_path: Path):
    fixture = _fixture()

    async def _run(tag: str) -> tuple[str, list[dict[str, Any]]]:
        await _reseed(seeded)
        adapter = ScriptedAdapter()
        await _initialise_adapter(adapter, fixture)
        engine, trace = _engine(seeded, tmp_path, seed=42, name=f"{tag}.jsonl")
        engine.adapter = adapter
        try:
            report = await engine.run_tick(0)
        finally:
            trace.close()
        rows = await _rows(
            seeded,
            "MATCH (t:Task) WHERE t.created_by = 'planner' "
            "RETURN t.key AS key, t.title AS title, t.priority AS priority, "
            "t.due_tick AS due_tick, t.created_tick AS created_tick ORDER BY t.key",
        )
        return report.deterministic_digest(), rows

    digest_a, rows_a = await _run("det-a")
    digest_b, rows_b = await _run("det-b")
    assert digest_a == digest_b
    assert rows_a == rows_b
    assert [row["key"] for row in rows_a] == ["daily:1:barris:0", "daily:1:marta:0"]
