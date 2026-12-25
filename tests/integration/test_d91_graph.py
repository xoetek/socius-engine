"""D91 integration (real Neo4j): temporal LOCATED_IN history, emergent KNOWS, trusted_company."""

from __future__ import annotations

from typing import Any

import pytest

from socius_engine.domain import Conflict, ErrorCode, ValidatedAction, ValidatedTurn
from socius_engine.graph import CHECK_QUERIES, GraphRepository
from socius_engine.graph.writer import Writer
from socius_engine.orchestrator import ConsistencyChecker

SESSION = "d91:test"


async def _rows(driver: Any, query: str, **params: object) -> list[dict[str, Any]]:
    async with driver.session() as session:
        result = await session.run(query, **params)
        return [dict(record) async for record in result]


async def _scalar(driver: Any, query: str, **params: object) -> Any:
    async with driver.session() as session:
        record = await (await session.run(query, **params)).single()
    assert record is not None, query
    return record[0]


async def _graph_version(driver: Any) -> int:
    return int((await GraphRepository(driver).world_state())["graph_version"])


async def _agent_version(driver: Any, agent: str) -> int:
    return int(await _scalar(driver, "MATCH (a:Agent {key: $agent}) RETURN a.version", agent=agent))


async def _history(driver: Any, agent: str) -> list[dict[str, Any]]:
    return await _rows(
        driver,
        "MATCH (:Agent {key: $agent})-[r:LOCATED_IN]->(l:Location) "
        "RETURN l.key AS loc, r.valid_from_tick AS f, r.valid_to_tick AS t ORDER BY f",
        agent=agent,
    )


async def _knows_props(driver: Any, source: str, target: str) -> dict[str, Any] | None:
    rows = await _rows(
        driver,
        "MATCH (a:Agent {key: $a})-[r:KNOWS]->(b:Agent {key: $b}) RETURN properties(r) AS props",
        a=source,
        b=target,
    )
    return dict(rows[0]["props"]) if rows else None


def _turn(
    *,
    turn_id: str,
    tick: int,
    agent_key: str,
    graph_version: int,
    expected_versions: dict[str, int],
    actions: tuple[ValidatedAction, ...],
) -> ValidatedTurn:
    return ValidatedTurn(
        turn_id=turn_id,
        session_id=SESSION,
        tick=tick,
        agent_key=agent_key,
        graph_version=graph_version,
        expected_versions=expected_versions,
        actions=actions,
    )


async def test_return_trip_keeps_three_temporal_stays_and_stale_arrival_conflicts(seeded):
    writer = Writer(seeded)
    repo = GraphRepository(seeded)

    # karczma [0..1] -> transit -> rynek [3..4] -> transit -> karczma [6..None]
    move_out = ValidatedAction(
        kind="move",
        params={
            "to_key": "rynek",
            "travel_ticks": 2,
            "path": ["karczma", "rynek"],
            "summary": "Kael wyrusza do Rynek.",
        },
    )
    await writer.commit_turn(
        _turn(
            turn_id="d91:move:1:kael",
            tick=1,
            agent_key="kael",
            graph_version=await _graph_version(seeded),
            expected_versions={"Agent:kael": await _agent_version(seeded, "kael")},
            actions=(move_out,),
        ),
        lease_owner="d91-move",
    )
    arrive_out = ValidatedAction(
        kind="arrive",
        params={"to_key": "rynek", "arrival_tick": 3, "summary": "Kael przybywa do Rynek."},
    )
    await writer.commit_turn(
        _turn(
            turn_id="d91:arrive:3:kael",
            tick=3,
            agent_key="kael",
            graph_version=await _graph_version(seeded),
            expected_versions={"Agent:kael": await _agent_version(seeded, "kael")},
            actions=(arrive_out,),
        ),
        lease_owner="d91-move",
    )
    move_back = ValidatedAction(
        kind="move",
        params={
            "to_key": "karczma",
            "travel_ticks": 2,
            "path": ["rynek", "karczma"],
            "summary": "Kael wraca do Karczma.",
        },
    )
    await writer.commit_turn(
        _turn(
            turn_id="d91:move:4:kael",
            tick=4,
            agent_key="kael",
            graph_version=await _graph_version(seeded),
            expected_versions={"Agent:kael": await _agent_version(seeded, "kael")},
            actions=(move_back,),
        ),
        lease_owner="d91-move",
    )
    arrive_back = ValidatedAction(
        kind="arrive",
        params={"to_key": "karczma", "arrival_tick": 6, "summary": "Kael przybywa do Karczma."},
    )
    await writer.commit_turn(
        _turn(
            turn_id="d91:arrive:6:kael",
            tick=6,
            agent_key="kael",
            graph_version=await _graph_version(seeded),
            expected_versions={"Agent:kael": await _agent_version(seeded, "kael")},
            actions=(arrive_back,),
        ),
        lease_owner="d91-move",
    )

    expected_history = [
        {"loc": "karczma", "f": 0, "t": 1},
        {"loc": "rynek", "f": 3, "t": 4},
        {"loc": "karczma", "f": 6, "t": None},
    ]
    assert await _history(seeded, "kael") == expected_history
    assert await repo.run_check("C05_location_cardinality") == []
    assert await repo.run_check("C07_duplicate_open_edges") == []
    consistency = await ConsistencyChecker(repo).run(list(CHECK_QUERIES))
    assert consistency.ok, consistency.to_json()
    assert (
        await _scalar(
            seeded,
            "MATCH (e:Entity:Event {key: 'e_move:kael:3:arrive'}) RETURN count(e)",
        )
        == 1
    )

    # A stale arrival replay fails the agent-version CAS and writes nothing new.
    gv_before = await _graph_version(seeded)
    version_before = await _agent_version(seeded, "kael")
    stale_arrival = ValidatedAction(
        kind="arrive",
        params={"to_key": "karczma", "arrival_tick": 6, "summary": "stale replay"},
    )
    with pytest.raises(Conflict) as exc:
        await writer.commit_turn(
            _turn(
                turn_id="d91:arrive:stale:6:kael",
                tick=6,
                agent_key="kael",
                graph_version=gv_before,
                expected_versions={"Agent:kael": version_before - 2},
                actions=(stale_arrival,),
            ),
            lease_owner="d91-move",
        )
    assert exc.value.code is ErrorCode.E_STALE_SNAPSHOT
    assert await _graph_version(seeded) == gv_before
    assert await _agent_version(seeded, "kael") == version_before
    assert await _history(seeded, "kael") == expected_history
    assert (
        await _scalar(
            seeded,
            "MATCH (e:Entity:Event {key: 'e_move:kael:3:arrive'}) RETURN count(e)",
        )
        == 1
    )
    assert await repo.run_check("C05_location_cardinality") == []
    assert await repo.run_check("C07_duplicate_open_edges") == []


async def test_relation_note_writer_creates_emergent_knows_edge_and_replays_noop(seeded):
    writer = Writer(seeded)
    assert await _knows_props(seeded, "barris", "kael") is None
    knows_before = int(await _scalar(seeded, "MATCH (:Agent)-[r:KNOWS]->(:Agent) RETURN count(r)"))

    speak = ValidatedAction(
        kind="speak",
        params={
            "targets": ["kael"],
            "summary": "Barris wita Kaela.",
            "location_key": "karczma",
            "private": False,
            "visibility": "PUBLIC",
        },
    )
    relation_note = ValidatedAction(
        kind="relation_note",
        params={
            "target_key": "kael",
            "trust_delta": 0.10,
            "affinity_delta": 0.10,
            "reason": "speak:warm",
        },
    )
    turn = _turn(
        turn_id="d91:speak:barris:1",
        tick=0,
        agent_key="barris",
        graph_version=await _graph_version(seeded),
        expected_versions={"Agent:barris": await _agent_version(seeded, "barris")},
        actions=(speak, relation_note),
    )
    outcome = await writer.commit_turn(turn, lease_owner="d91-speak")
    assert outcome.replayed is False

    props = await _knows_props(seeded, "barris", "kael")
    assert props is not None
    assert props["trust"] == pytest.approx(0.10)
    assert props["affinity"] == pytest.approx(0.60)
    assert props["version"] == 1
    assert props["last_reason"] == "speak:warm"
    assert props["last_interaction_tick"] == 0
    assert props["since_tick"] == 0 and props["valid_from_tick"] == 0
    # Neo4j properties(r) omits null-valued properties on the open edge.
    assert props.get("valid_to_tick") is None
    assert (
        int(await _scalar(seeded, "MATCH (:Agent)-[r:KNOWS]->(:Agent) RETURN count(r)"))
        == knows_before + 1
    )

    # Identical turn replay is a no-op: edge, graph version and audit count unchanged.
    gv_after = await _graph_version(seeded)
    audits_before = int(await _scalar(seeded, "MATCH (t:_TurnAudit) RETURN count(t)"))
    replay = await writer.commit_turn(turn, lease_owner="d91-speak")
    assert replay.replayed is True
    assert replay.graph_version_after == gv_after
    assert await _knows_props(seeded, "barris", "kael") == props
    assert await _graph_version(seeded) == gv_after
    assert int(await _scalar(seeded, "MATCH (t:_TurnAudit) RETURN count(t)")) == audits_before


async def test_trusted_company_signal_uses_active_outgoing_knows_of_co_located_peers(seeded):
    repo = GraphRepository(seeded)
    # Fixture: kael and barris are co-located at karczma; barris has no outgoing KNOWS.
    async with seeded.session() as session:
        await session.run(
            "MATCH (a:Agent {key: 'kael'})-[r:KNOWS]->(b:Agent {key: 'barris'}) SET r.trust = 0.6"
        )
    rows = {str(row["agent"]): row for row in await repo.activation_signals(0)}
    assert rows["kael"]["trusted_company"] == pytest.approx(0.6)
    assert rows["barris"]["trusted_company"] == pytest.approx(0.0)
    assert rows["marta"]["trusted_company"] == pytest.approx(0.0)

    # An in-transit trusted agent (no open LOCATED_IN) is excluded from trusted company.
    async with seeded.session() as session:
        await session.run(
            "MATCH (a:Agent {key: 'kael'}) MATCH (b:Agent {key: 'marta'}) "
            "MERGE (a)-[r:KNOWS]->(b) "
            "SET r.trust = 1.0, r.affinity = 0.9, r.valid_from_tick = 0, r.valid_to_tick = NULL, "
            "r.version = 1"
        )
        await session.run(
            "MATCH (a:Agent {key: 'marta'})-[r:LOCATED_IN]->(:Location) "
            "SET r.valid_to_tick = 0 "
            "WITH a SET a.moving_to = 'karczma', a.moving_from = 'rynek', "
            "a.arrival_tick = 2, a.travel_ticks = 2, a.moving_path = ['rynek', 'karczma']"
        )
    rows = {str(row["agent"]): row for row in await repo.activation_signals(1)}
    assert rows["kael"]["trusted_company"] == pytest.approx(0.6)

    # An actor in transit has no current location, so trusted company is 0.0.
    async with seeded.session() as session:
        await session.run(
            "MATCH (a:Agent {key: 'kael'})-[r:LOCATED_IN]->(:Location) "
            "SET r.valid_to_tick = 1 "
            "WITH a SET a.moving_to = 'rynek', a.moving_from = 'karczma', "
            "a.arrival_tick = 3, a.travel_ticks = 2, a.moving_path = ['karczma', 'rynek']"
        )
    rows = {str(row["agent"]): row for row in await repo.activation_signals(2)}
    assert rows["kael"]["trusted_company"] == pytest.approx(0.0)
