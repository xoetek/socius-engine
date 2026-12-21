"""D49 integration: movement realism against real Neo4j (departure, arrival, C05, visibility).

Deterministic tests are the mechanism evidence; the recorded provider pair is observability only.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest

from socius_engine.domain import (
    Conflict,
    ErrorCode,
    ObservationEvent,
    ValidatedAction,
    ValidatedTurn,
    WorldFixture,
)
from socius_engine.graph import GraphRAGRetriever, GraphRepository, load_fixture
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

WORLD = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"
SESSION = "d49"


def _payload(agent: str, action: dict[str, Any]) -> str:
    return json.dumps(
        {
            "schema_version": "1.0",
            "decision_id": "00000000-0000-4000-8000-000000000001",
            "session_id": SESSION,
            "tick_id": 0,
            "agent_id": agent,
            "context_id": "00000000-0000-4000-8000-000000000002",
            "action": action,
            "rationale": "ruch",
        },
        ensure_ascii=False,
    )


def _move(agent: str, destination: str = "l:rynek") -> str:
    return _payload(
        agent,
        {"type": "MOVE_TO", "target_location_id": destination, "rationale": "idę"},
    )


def _wait(agent: str) -> str:
    return _payload(agent, {"type": "WAIT", "duration_ticks": 1, "rationale": "czekam"})


def _interact(agent: str, verb: str, item: str) -> str:
    return _payload(
        agent,
        {"type": "INTERACT_WITH", "target_object_id": item, "verb": verb, "rationale": "działam"},
    )


def _pay(agent: str, target: str, amount: int = 2) -> str:
    return _payload(
        agent,
        {
            "type": "PAY_GOLD",
            "target_agent_id": f"a:{target}",
            "amount": amount,
            "rationale": "płacę",
        },
    )


def _runner(driver: Any, responses: list[str], *, session: str = SESSION) -> TurnRunner:
    repo = GraphRepository(driver)
    return TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=MockInference(responses),
        gatekeeper=TransactionGatekeeper(repo, Writer(driver)),
        executor=ActionExecutor(),
        context_builder=ContextBuilder(budget_tokens=2000),
        session_id=session,
    )


async def _rows(driver: Any, query: str, **params: object) -> list[dict[str, Any]]:
    async with driver.session() as session:
        result = await session.run(query, **params)
        return [dict(record) async for record in result]


async def _scalar(driver: Any, query: str, **params: object) -> Any:
    async with driver.session() as session:
        record = await (await session.run(query, **params)).single()
    assert record is not None, query
    return record[0]


async def _agent_props(driver: Any, agent: str) -> dict[str, Any]:
    rows = await _rows(
        driver,
        "MATCH (a:Agent {key: $agent}) RETURN properties(a) AS props",
        agent=agent,
    )
    return dict(rows[0]["props"])


async def _open_locations(driver: Any, agent: str) -> list[str]:
    rows = await _rows(
        driver,
        "MATCH (:Agent {key: $agent})-[r:LOCATED_IN]->(l:Location) "
        "WHERE r.valid_to_tick IS NULL RETURN l.key AS key ORDER BY l.key",
        agent=agent,
    )
    return [str(row["key"]) for row in rows]


async def _event_rows(driver: Any, key: str) -> list[dict[str, Any]]:
    return await _rows(
        driver,
        "MATCH (e:Entity:Event {key: $key}) "
        "OPTIONAL MATCH (e)-[:OCCURRED_AT]->(l:Location) "
        "RETURN properties(e) AS props, collect(DISTINCT l.key) AS locations",
        key=key,
    )


async def _participants(driver: Any, key: str) -> list[dict[str, str]]:
    rows = await _rows(
        driver,
        "MATCH (a:Agent)-[r:PARTICIPATED_IN]->(:Event {key: $key}) "
        "RETURN a.key AS agent, r.role AS role ORDER BY a.key",
        key=key,
    )
    return [{"agent": str(row["agent"]), "role": str(row["role"])} for row in rows]


class _RecordingAdapter(NullAdapter):
    def __init__(self) -> None:
        self.applied: list[tuple[int, list[Any]]] = []

    async def apply_actions(self, tick: int, commands: list[Any]) -> list[str]:  # type: ignore[override]
        self.applied.append((tick, list(commands)))
        return [str(getattr(command, "correlation_id", "")) for command in commands]


def _event(agent: str, tick: int) -> ObservationEvent:
    return ObservationEvent(
        event_id=uuid4(),
        session_id=SESSION,
        tick_id=tick,
        occurred_at=datetime.now(UTC),
        kind="AGENT_SPEECH",
        source="adapter",
        actor_id=agent,
    )


async def test_seed_connects_route_is_symmetric_and_single_stored(seeded):
    fixture = WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))
    await load_fixture(seeded, fixture)
    stored = await _rows(
        seeded,
        "MATCH (a:Location)-[r:CONNECTS]->(b:Location) "
        "RETURN a.key AS from_key, b.key AS to_key, r.travel_ticks AS travel_ticks, "
        "r.since_tick AS since_tick",
    )
    assert stored == [
        {"from_key": "karczma", "to_key": "rynek", "travel_ticks": 2, "since_tick": 0}
    ]
    repo = GraphRepository(seeded)
    routes = await repo.routes()
    pairs = {(edge.from_key, edge.to_key, edge.travel_ticks) for edge in routes}
    assert ("karczma", "rynek", 2) in pairs
    assert ("rynek", "karczma", 2) in pairs

    ctx = await repo.ego_subgraph("kael", 0, depth=2, allowed_visibility=["PUBLIC"])
    built = ContextBuilder(budget_tokens=2000).build(ctx, agent_key="kael", routes=routes)
    line = next(x for x in built.text.splitlines() if x.startswith("MIEJSCE l:karczma"))
    assert "|wyjscia=rynek(2)" in line


async def test_full_departure_arrival_flow_command_once_and_replay_noop(seeded, tmp_path):
    repo = GraphRepository(seeded)
    runner = _runner(seeded, [_move("kael"), _wait("kael")])
    adapter = _RecordingAdapter()
    queue = EventQueue()
    queue.ingest(_event("kael", 0))
    queue.ingest(_event("kael", 2))
    trace = TraceWriter(tmp_path / "full-flow.jsonl")
    engine = TickEngine(
        adapter=adapter,
        event_queue=queue,
        trace=trace,
        session_seed=42,
        agents=["kael", "barris", "marta"],
        session_id=SESSION,
        repository=repo,
        writer=Writer(seeded),
        turn_runner=runner,
        enable_planner=False,
    )
    # --- tick 0: departure ---------------------------------------------------
    depart = await engine.run_tick(0)
    assert depart.status == "COMMIT" and depart.arrival_errors == 0
    assert [a.action_type for a in depart.agents if a.agent_id == "kael"] == ["MOVE_TO"]
    move_commands = [c for c in depart.commands if c.action.type == "MOVE_TO"]
    assert len(move_commands) == 1
    world_command = runner.executor.to_world_command(move_commands[0])
    assert world_command.action_type == "MOVE"
    assert world_command.target_id == "l:rynek"
    assert world_command.payload["travel_ticks"] == 2
    assert world_command.payload["path"] == ["karczma", "rynek"]
    assert adapter.applied[0][0] == 0
    assert [c.action_type for _, cmds in adapter.applied for c in cmds] == ["MOVE"]

    assert await _open_locations(seeded, "kael") == []
    props = await _agent_props(seeded, "kael")
    assert props["moving_to"] == "rynek"
    assert props["moving_from"] == "karczma"
    assert props["arrival_tick"] == 2
    assert props["travel_ticks"] == 2
    assert props["moving_path"] == ["karczma", "rynek"]
    assert (
        await _scalar(
            seeded,
            "MATCH (:Agent {key:'kael'})-[r:LOCATED_IN]->(:Location {key:'karczma'}) "
            "RETURN r.valid_to_tick",
        )
        == 0
    )

    depart_key = f"e_{SESSION}:0:kael:move"
    events = await _event_rows(seeded, depart_key)
    assert len(events) == 1
    assert events[0]["props"]["kind"] == "movement"
    assert events[0]["props"]["visibility"] == "PUBLIC"
    assert events[0]["locations"] == ["karczma"]
    assert "kael" in events[0]["props"]["summary"]
    assert "karczma" in events[0]["props"]["summary"]
    assert "rynek" in events[0]["props"]["summary"]
    assert await _participants(seeded, depart_key) == [
        {"agent": "barris", "role": "witness"},
        {"agent": "kael", "role": "actor"},
    ]

    # --- tick 1: in transit, no location and no turn -------------------------
    in_transit_report = await engine.run_tick(1)
    assert in_transit_report.status == "COMMIT"
    assert [a for a in in_transit_report.agents if a.agent_id == "kael"] == []
    assert await repo.run_check("C05_location_cardinality") == []

    # --- tick 2: arrival before activation; kael acts at its arrival tick ----
    arrive_report = await engine.run_tick(2)
    assert arrive_report.status == "COMMIT" and arrive_report.arrival_errors == 0
    kael_turns = [a for a in arrive_report.agents if a.agent_id == "kael"]
    assert kael_turns and kael_turns[0].degraded is False
    assert kael_turns[0].action_type == "WAIT"
    assert all(c.action.type != "MOVE_TO" for c in arrive_report.commands)
    applied_tick2 = [c for tick, cmds in adapter.applied if tick == 2 for c in cmds]
    assert all(c.action_type != "MOVE" for c in applied_tick2)

    assert await _open_locations(seeded, "kael") == ["rynek"]
    arrived = await _agent_props(seeded, "kael")
    assert arrived.get("moving_to") is None
    assert arrived.get("moving_from") is None
    assert arrived.get("arrival_tick") is None
    assert arrived.get("travel_ticks") is None
    assert arrived.get("moving_path") is None
    assert (
        await _scalar(
            seeded,
            "MATCH (:Agent {key:'kael'})-[r:LOCATED_IN]->(:Location {key:'rynek'}) "
            "WHERE r.valid_to_tick IS NULL RETURN count(r)",
        )
        == 1
    )
    assert await repo.run_check("C05_location_cardinality") == []

    arrive_key = "e_move:kael:2:arrive"
    arrival_events = await _event_rows(seeded, arrive_key)
    assert len(arrival_events) == 1
    assert arrival_events[0]["props"]["kind"] == "movement"
    assert arrival_events[0]["props"]["visibility"] == "PUBLIC"
    assert arrival_events[0]["props"]["tick"] == 2
    assert arrival_events[0]["locations"] == ["rynek"]
    assert "karczma" in arrival_events[0]["props"]["summary"]
    assert "rynek" in arrival_events[0]["props"]["summary"]
    assert await _participants(seeded, arrive_key) == [
        {"agent": "kael", "role": "actor"},
        {"agent": "marta", "role": "witness"},
    ]

    trace.close()

    # Arrival Event is visible to the co-located witness next tick, not to a far agent.
    marta_ctx = await repo.ego_subgraph("marta", 3, depth=2, allowed_visibility=["PUBLIC"])
    assert arrive_key in {node.key for node in marta_ctx.nodes}
    assert any(
        str(event.get("key")) == arrive_key for event in await repo.recent_events("marta", 3)
    )
    marta_built = ContextBuilder(budget_tokens=2000).build(
        marta_ctx, agent_key="marta", tasks=await repo.open_tasks("marta")
    )
    assert any(
        line.startswith("ZDARZ") and arrival_events[0]["props"]["summary"] in line
        for line in marta_built.text.splitlines()
    )
    barris_ctx = await repo.ego_subgraph("barris", 3, depth=2, allowed_visibility=["PUBLIC"])
    assert arrive_key not in {node.key for node in barris_ctx.nodes}
    assert not any(
        str(event.get("key")) == arrive_key for event in await repo.recent_events("barris", 3)
    )

    # --- replay of departure and arrival is a no-op (keys / version) ---------
    gv = int((await repo.world_state())["graph_version"])
    replay_move = await Writer(seeded).commit_turn(
        ValidatedTurn(
            turn_id=f"{SESSION}:0:kael",
            session_id=SESSION,
            tick=0,
            agent_key="kael",
            graph_version=0,
            expected_versions={"Agent:kael": 1},
            actions=(
                ValidatedAction(
                    kind="move",
                    params={
                        "to_key": "rynek",
                        "travel_ticks": 2,
                        "path": ["karczma", "rynek"],
                        "summary": "replay",
                    },
                ),
            ),
        )
    )
    assert replay_move.replayed is True
    assert int((await repo.world_state())["graph_version"]) == gv
    assert len(await _event_rows(seeded, depart_key)) == 1
    assert len(await _event_rows(seeded, arrive_key)) == 1

    replay_arrive = await Writer(seeded).commit_turn(
        ValidatedTurn(
            turn_id=f"{SESSION}:move:kael:2:2:kael",
            session_id=SESSION,
            tick=2,
            agent_key="kael",
            graph_version=gv - 1,
            expected_versions={"Agent:kael": 1},
            actions=(
                ValidatedAction(
                    kind="arrive",
                    params={"to_key": "rynek", "arrival_tick": 2, "summary": "replay"},
                ),
            ),
        )
    )
    assert replay_arrive.replayed is True
    assert int((await repo.world_state())["graph_version"]) == gv
    assert len(await _event_rows(seeded, arrive_key)) == 1
    assert await repo.due_arrivals(2) == []


async def test_in_transit_agent_has_no_visibility_and_effects_are_refused(seeded):
    repo = GraphRepository(seeded)
    departure = await _runner(seeded, [_move("kael")]).run("kael", 0)
    assert departure.report.degraded is False

    # The in-transit agent is not a witness to an event at the place it left.
    dropped = await _runner(seeded, [_interact("barris", "DROP", "i:i_noz")]).run("barris", 1)
    assert dropped.report.degraded is False, dropped.report.errors
    drop_key = f"e_{SESSION}:1:barris:drop:i_noz"
    participants = await _participants(seeded, drop_key)
    assert {"agent": "kael", "role": "witness"} not in participants
    assert {"agent": "barris", "role": "actor"} in participants

    ctx_kael = await repo.ego_subgraph("kael", 1, depth=2, allowed_visibility=["PUBLIC"])
    assert drop_key not in {node.key for node in ctx_kael.nodes}
    assert await _open_locations(seeded, "kael") == []
    built_kael = ContextBuilder(budget_tokens=2000).build(
        ctx_kael, agent_key="kael", routes=await repo.routes()
    )
    assert "LOKALIZACJA l:?" in built_kael.text
    assert "wspolobecni=a:" not in built_kael.text
    assert not any(
        str(event.get("key")) == drop_key for event in await repo.recent_events("kael", 1)
    )

    # A model turn that arises while in transit gets typed E_IN_TRANSIT for every
    # co-location-dependent action (and MOVE_TO), never a write.
    gv_before = int((await repo.world_state())["graph_version"])
    transit_payloads = [
        _move("kael", "l:karczma"),
        _interact("kael", "DROP", "i:i_noz"),
        _interact("kael", "USE", "i:i_noz"),
        _interact("kael", "GIVE", "i:i_noz"),
        _interact("kael", "TAKE", "i:i_noz"),
        _pay("kael", "barris"),
    ]
    for payload in transit_payloads:
        result = await _runner(seeded, [payload, payload, payload]).run("kael", 1)
        assert result.report.degraded is True
        assert result.report.rejected_attempts
        assert all(
            attempt.error_code == ErrorCode.E_IN_TRANSIT.value
            for attempt in result.report.rejected_attempts
        ), payload
    assert int((await repo.world_state())["graph_version"]) == gv_before

    # Co-location preconditions for other agents: kael is nowhere on the map.
    pay = await _runner(
        seeded, [_pay("barris", "kael"), _pay("barris", "kael"), _pay("barris", "kael")]
    ).run("barris", 1)
    assert pay.report.degraded is True
    assert all(
        attempt.error_code == ErrorCode.E_NOT_CO_LOCATED.value
        for attempt in pay.report.rejected_attempts
    )
    give = await _runner(seeded, [_interact("barris", "GIVE", "i:mieszec")] * 3).run("barris", 1)
    assert give.report.degraded is True
    assert give.report.rejected_attempts
    # No payment or ownership change happened.
    assert await _scalar(seeded, "MATCH (a:Agent {key:'kael'}) RETURN a.gold") == 14
    assert await _scalar(seeded, "MATCH (i:Item {key:'i_mieszec'}) RETURN i.owner_key") == "barris"
    assert await repo.run_check("C05_location_cardinality") == []


async def test_stale_departure_agent_version_is_stale_snapshot(seeded):
    repo = GraphRepository(seeded)
    snapshot = await repo.ego_subgraph("kael", 0, depth=1, allowed_visibility=["PUBLIC"])
    gv_before = int((await repo.world_state())["graph_version"])
    with pytest.raises(Conflict) as exc:
        await Writer(seeded).commit_turn(
            ValidatedTurn(
                turn_id="d49:stale:0:kael",
                session_id=SESSION,
                tick=0,
                agent_key="kael",
                graph_version=gv_before,
                expected_versions={"Agent:kael": snapshot.lock_tokens["Agent:kael"].version + 5},
                actions=(
                    ValidatedAction(
                        kind="move",
                        params={
                            "to_key": "rynek",
                            "travel_ticks": 2,
                            "path": ["karczma", "rynek"],
                            "summary": "stale",
                        },
                    ),
                ),
            )
        )
    assert exc.value.code is ErrorCode.E_STALE_SNAPSHOT
    assert int((await repo.world_state())["graph_version"]) == gv_before
    assert await _open_locations(seeded, "kael") == ["karczma"]
    assert (await _agent_props(seeded, "kael")).get("moving_to") is None


async def test_arrival_failure_is_counted_not_fatal_and_retries_next_tick(
    seeded, monkeypatch, tmp_path
):
    repo = GraphRepository(seeded)
    departure = await _runner(seeded, [_move("kael")]).run("kael", 0)
    assert departure.report.degraded is False

    original_due = repo.due_arrivals

    async def stale_due(tick: int) -> list[dict[str, Any]]:
        rows = await original_due(tick)
        for row in rows:
            row["version"] = 999  # force the Agent version CAS to fail
        return rows

    monkeypatch.setattr(repo, "due_arrivals", stale_due)
    trace = TraceWriter(tmp_path / "arrival-error.jsonl")
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=trace,
        session_seed=42,
        agents=["kael", "barris", "marta"],
        session_id=SESSION,
        repository=repo,
        writer=Writer(seeded),
        turn_runner=_runner(seeded, []),
        enable_planner=False,
    )
    try:
        failed = await engine.run_tick(2)
        assert failed.status == "COMMIT"
        assert failed.arrival_errors == 1
        assert any("kael" in error for error in engine.arrival_errors)
        # The failed arrival left the agent in transit (tick did not abort).
        assert (await _agent_props(seeded, "kael")).get("moving_to") == "rynek"
        assert await _open_locations(seeded, "kael") == []
        assert await repo.run_check("C05_location_cardinality") == []

        monkeypatch.setattr(repo, "due_arrivals", original_due)
        recovered = await engine.run_tick(3)
        assert recovered.status == "COMMIT"
        assert recovered.arrival_errors == 1  # cumulative counter, not swallowed
        assert await _open_locations(seeded, "kael") == ["rynek"]
        arrived = await _agent_props(seeded, "kael")
        assert arrived.get("moving_to") is None and arrived.get("arrival_tick") is None
        assert len(await _event_rows(seeded, "e_move:kael:2:arrive")) == 1
        assert await repo.run_check("C05_location_cardinality") == []
    finally:
        trace.close()


async def test_c05_accepts_transit_and_rejects_broken_location_states(seeded):
    repo = GraphRepository(seeded)
    checker = repo.run_check
    assert await checker("C05_location_cardinality") == []

    departure = await _runner(seeded, [_move("kael")]).run("kael", 0)
    assert departure.report.degraded is False
    assert await checker("C05_location_cardinality") == []

    # only one journey property set -> invalid
    async with seeded.session() as session:
        await session.run("MATCH (a:Agent {key:'kael'}) REMOVE a.arrival_tick")
    rows = await checker("C05_location_cardinality")
    assert any(row["a.key"] == "kael" for row in rows)

    # restore transit, then add an open LOCATED_IN alongside it -> invalid
    async with seeded.session() as session:
        await session.run(
            "MATCH (a:Agent {key:'kael'}) SET a.arrival_tick = 2 "
            "WITH a MATCH (l:Location {key:'rynek'}) "
            "CREATE (a)-[:LOCATED_IN {valid_from_tick: 1, since_tick: 1, valid_to_tick: null, version: 1}]->(l)"
        )
    rows = await checker("C05_location_cardinality")
    assert any(row["a.key"] == "kael" for row in rows)

    # restore valid transit and mark an agent dead with an open location -> invalid
    async with seeded.session() as session:
        await session.run(
            "MATCH (a:Agent {key:'kael'})-[r:LOCATED_IN]->(:Location {key:'rynek'}) DELETE r"
        )
    assert await checker("C05_location_cardinality") == []
    async with seeded.session() as session:
        await session.run("MATCH (a:Agent {key:'barris'}) SET a.status = 'dead'")
    rows = await checker("C05_location_cardinality")
    assert any(row["a.key"] == "barris" for row in rows)
