"""D48 integration: typed world effects against real Neo4j (DROP/USE/PAY_GOLD + delivery guard).

Each test drives the product ``TurnRunner``/``TransactionGatekeeper``/``Writer`` path and then
reads the committed graph directly. Deterministic tests are the mechanism evidence; the recorded
provider pair is observability only.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from socius_engine.domain import (
    Conflict,
    ErrorCode,
    ValidatedAction,
    ValidatedTurn,
    WorldFixture,
)
from socius_engine.graph import GraphRAGRetriever, GraphRepository
from socius_engine.graph.writer import Writer
from socius_engine.inference import MockInference
from socius_engine.orchestrator import (
    ActionExecutor,
    ContextBuilder,
    TransactionGatekeeper,
    TurnRunner,
)

WORLD = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"
SESSION = "d48"


def _payload(agent: str, action: dict[str, object], *, task: str | None = None) -> str:
    payload: dict[str, object] = {
        "schema_version": "1.0",
        "decision_id": "00000000-0000-4000-8000-000000000001",
        "session_id": SESSION,
        "tick_id": 0,
        "agent_id": agent,
        "context_id": "00000000-0000-4000-8000-000000000002",
        "action": action,
        "rationale": "efekt świata",
    }
    if task is not None:
        payload["task_ref"] = {"task_id": task, "title": "zadanie", "status": "in_progress"}
    return json.dumps(payload, ensure_ascii=False)


def _interact(agent: str, verb: str, item: str) -> str:
    return _payload(
        agent,
        {
            "type": "INTERACT_WITH",
            "target_object_id": item,
            "verb": verb,
            "rationale": "działanie",
        },
    )


def _pay(agent: str, target: str, amount: int) -> str:
    return _payload(
        agent,
        {
            "type": "PAY_GOLD",
            "target_agent_id": f"a:{target}",
            "amount": amount,
            "rationale": "płacę",
        },
    )


def _task(agent: str, task: str, kind: str, outcome: str = "SUCCESS") -> str:
    action: dict[str, object] = {"type": kind, "task_id": task, "rationale": "praca"}
    if kind == "COMPLETE_TASK":
        action["outcome"] = outcome
    return _payload(agent, action, task=task)


def _runner(driver: Any, responses: list[str]) -> TurnRunner:
    repo = GraphRepository(driver)
    return TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=MockInference(responses),
        gatekeeper=TransactionGatekeeper(repo, Writer(driver)),
        executor=ActionExecutor(),
        context_builder=ContextBuilder(budget_tokens=2000),
        session_id=SESSION,
    )


async def _scalar(driver: Any, query: str, **params: object) -> Any:
    async with driver.session() as session:
        record = await (await session.run(query, **params)).single()
    assert record is not None, query
    return record[0]


async def _rows(driver: Any, query: str, **params: object) -> list[dict[str, Any]]:
    async with driver.session() as session:
        result = await session.run(query, **params)
        return [dict(record) async for record in result]


async def _graph_version(driver: Any) -> int:
    return int((await GraphRepository(driver).world_state())["graph_version"])


async def _move_agent(driver: Any, agent: str, location: str, tick: int) -> None:
    async with driver.session() as session:
        await session.run(
            "MATCH (a:Agent {key: $agent})-[r:LOCATED_IN]->() "
            "WHERE r.valid_to_tick IS NULL SET r.valid_to_tick = $tick",
            agent=agent,
            tick=tick,
        )
        await session.run(
            "MATCH (a:Agent {key: $agent}), (l:Location {key: $location}) "
            "CREATE (a)-[r:LOCATED_IN {valid_from_tick: $tick, since_tick: $tick, "
            "valid_to_tick: null, source: 'world_init', confidence: 1.0, version: 1}]->(l) "
            "SET a.version = coalesce(a.version, 1) + 1, a.updated_tick = $tick",
            agent=agent,
            location=location,
            tick=tick,
        )


# -- A3: DROP + TAKE co-location ----------------------------------------------


async def test_drop_places_item_closes_owns_writes_trade_event_and_is_witness_visible(seeded):
    gv_before = await _graph_version(seeded)
    # A stale Item version is still E_STALE_SNAPSHOT (the version guard runs before the write) and
    # the failed transaction leaves ownership unchanged.
    stale_drop = ValidatedTurn(
        turn_id="d48:drop:stale",
        session_id=SESSION,
        tick=0,
        agent_key="barris",
        graph_version=gv_before,
        expected_versions={"Item:i_noz": 999},
        actions=(
            ValidatedAction(kind="drop_item", params={"item_key": "i_noz", "summary": "stale"}),
        ),
    )
    with pytest.raises(Conflict) as stale_exc:
        await Writer(seeded).commit_turn(stale_drop)
    assert stale_exc.value.code is ErrorCode.E_STALE_SNAPSHOT
    assert await _scalar(seeded, "MATCH (i:Item {key:'i_noz'}) RETURN i.owner_key") == "barris"
    assert await _graph_version(seeded) == gv_before

    result = await _runner(seeded, [_interact("barris", "DROP", "i:i_noz")]).run("barris", 0)
    assert result.report.degraded is False, result.report.errors
    assert result.report.action_type == "INTERACT_WITH"
    assert result.command is not None
    assert result.command.action.type == "INTERACT_WITH"

    item = (
        await _rows(
            seeded,
            "MATCH (i:Entity:Item {key:'i_noz'}) RETURN properties(i) AS props",
        )
    )[0]["props"]
    assert item.get("owner_key") is None
    assert item.get("owner_id") is None
    assert item["visibility"] == "PUBLIC"
    assert item["version"] == 2

    assert (
        await _scalar(
            seeded,
            "MATCH (:Agent)-[r:OWNS]->(:Item {key:'i_noz'}) WHERE r.valid_to_tick IS NULL "
            "RETURN count(r)",
        )
        == 0
    )
    owns = (
        await _rows(
            seeded,
            "MATCH (:Agent)-[r:OWNS]->(:Item {key:'i_noz'}) RETURN properties(r) AS props",
        )
    )[0]["props"]
    assert owns["valid_to_tick"] == 0 and owns["version"] == 2

    placed = await _rows(
        seeded,
        "MATCH (i:Item {key:'i_noz'})-[r:LOCATED_IN]->(l:Location) "
        "WHERE r.valid_to_tick IS NULL "
        "RETURN l.key AS location, properties(r) AS props",
    )
    assert len(placed) == 1
    assert placed[0]["location"] == "karczma"
    assert placed[0]["props"]["since_tick"] == 0
    assert placed[0]["props"]["valid_from_tick"] == 0

    event_key = "e_d48:0:barris:drop:i_noz"
    events = await _rows(
        seeded,
        "MATCH (e:Entity:Event {key: $key}) "
        "OPTIONAL MATCH (e)-[:OCCURRED_AT]->(l:Location) "
        "RETURN properties(e) AS props, collect(DISTINCT l.key) AS locations",
        key=event_key,
    )
    assert len(events) == 1
    props = events[0]["props"]
    assert props["kind"] == "trade"
    assert props["visibility"] == "PUBLIC"
    assert props["summary"] == "barris upuszcza i_noz"
    assert props["actor_key"] == "barris"
    assert events[0]["locations"] == ["karczma"]
    participants = await _rows(
        seeded,
        "MATCH (a:Agent)-[r:PARTICIPATED_IN]->(:Event {key: $key}) "
        "RETURN a.key AS agent, r.role AS role ORDER BY a.key",
        key=event_key,
    )
    # kael is co-located at karczma and becomes a witness (so ego_vis admits the Event).
    assert participants == [
        {"agent": "barris", "role": "actor"},
        {"agent": "kael", "role": "witness"},
    ]

    # A co-located witness sees the event in its next-tick slice and recent-events read.
    repo = GraphRepository(seeded)
    slice_ = await repo.ego_subgraph("kael", 1, depth=2, allowed_visibility=["PUBLIC"])
    assert event_key in {node.key for node in slice_.nodes}
    recent = await repo.recent_events("kael", 1)
    assert any(str(event.get("key")) == event_key for event in recent)
    assert await _graph_version(seeded) == gv_before + 1

    # Replaying the same turn is a no-op: the Writer replay check runs before any guard/write,
    # even when the committed graph has since changed (item no longer owned).
    replay_turn = ValidatedTurn(
        turn_id="d48:0:barris",
        session_id=SESSION,
        tick=0,
        agent_key="barris",
        graph_version=gv_before,
        expected_versions={"Item:i_noz": 1},
        actions=(
            ValidatedAction(
                kind="drop_item",
                params={"item_key": "i_noz", "summary": "barris upuszcza i_noz"},
            ),
        ),
    )
    replay = await Writer(seeded).commit_turn(replay_turn)
    assert replay.replayed is True
    assert await _graph_version(seeded) == gv_before + 1
    assert await _scalar(seeded, "MATCH (e:Event {key: $key}) RETURN count(e)", key=event_key) == 1
    assert (
        await _scalar(
            seeded,
            "MATCH (:Item {key:'i_noz'})-[r:LOCATED_IN {since_tick:0}]->(:Location) RETURN count(r)",
        )
        == 1
    )


async def test_take_placed_item_requires_colocation_and_unplaced_item_keeps_old_behaviour(seeded):
    dropped = await _runner(seeded, [_interact("barris", "DROP", "i:i_noz")]).run("barris", 0)
    assert dropped.report.degraded is False, dropped.report.errors

    # Direct-writer mismatch: the actor is elsewhere, the committed graph refuses with
    # E_NOT_CO_LOCATED; the old CAS semantics (no row on stale version) still hold.
    await _move_agent(seeded, "barris", "rynek", 1)
    item_version = int(await _scalar(seeded, "MATCH (i:Item {key:'i_noz'}) RETURN i.version"))
    gv = await _graph_version(seeded)
    writer = Writer(seeded)
    wrong_place = ValidatedTurn(
        turn_id="d48:take:wrong-place",
        session_id=SESSION,
        tick=2,
        agent_key="barris",
        graph_version=gv,
        expected_versions={"Item:i_noz": item_version},
        actions=(ValidatedAction(kind="item_claim", params={"item_key": "i_noz"}),),
    )
    with pytest.raises(Conflict) as exc:
        await writer.commit_turn(wrong_place)
    assert exc.value.code is ErrorCode.E_NOT_CO_LOCATED
    assert (
        await _scalar(seeded, "MATCH (i:Item {key:'i_noz'}) RETURN coalesce(i.owner_key, '')") == ""
    )
    assert await _graph_version(seeded) == gv

    stale = ValidatedTurn(
        turn_id="d48:take:stale",
        session_id=SESSION,
        tick=2,
        agent_key="kael",
        graph_version=gv,
        expected_versions={"Item:i_noz": 999},
        actions=(ValidatedAction(kind="item_claim", params={"item_key": "i_noz"}),),
    )
    with pytest.raises(Conflict) as stale_exc:
        await writer.commit_turn(stale)
    assert stale_exc.value.code is ErrorCode.E_STALE_SNAPSHOT

    # Co-located kael takes the placed item: OWNS opens, the LOCATED_IN edge closes.
    taken = await _runner(seeded, [_interact("kael", "TAKE", "i:i_noz")]).run("kael", 1)
    assert taken.report.degraded is False, taken.report.errors
    assert await _scalar(seeded, "MATCH (i:Item {key:'i_noz'}) RETURN i.owner_key") == "kael"
    assert await _scalar(seeded, "MATCH (i:Item {key:'i_noz'}) RETURN i.visibility") == "OWNER"
    assert (
        await _scalar(
            seeded,
            "MATCH (i:Item {key:'i_noz'})-[r:LOCATED_IN]->(:Location) "
            "WHERE r.valid_to_tick IS NULL RETURN count(r)",
        )
        == 0
    )
    assert (
        await _scalar(
            seeded,
            "MATCH (a:Agent)-[r:OWNS]->(:Item {key:'i_noz'}) WHERE r.valid_to_tick IS NULL "
            "RETURN a.key",
        )
        == "kael"
    )

    # Unplaced item keeps the old behaviour: any actor may claim it without a location edge.
    async with seeded.session() as session:
        await session.run(
            "MERGE (i:Entity:Item {key:'i_loose'}) "
            "SET i.label='Item', i.name='luźny', i.kind='tool', i.value=1, i.portable=true, "
            "i.visibility='PUBLIC', i.version=1, i.source='world_init', i.confidence=1.0, "
            "i.schema_version=1, i.created_tick=0, i.updated_tick=0, i.owner_key=NULL"
        )
    gv_loose = await _graph_version(seeded)
    unplaced = await Writer(seeded).commit_turn(
        ValidatedTurn(
            turn_id="d48:take:loose",
            session_id=SESSION,
            tick=2,
            agent_key="marta",
            graph_version=gv_loose,
            expected_versions={"Item:i_loose": 1},
            actions=(ValidatedAction(kind="item_claim", params={"item_key": "i_loose"}),),
        )
    )
    assert unplaced.replayed is False
    assert await _scalar(seeded, "MATCH (i:Item {key:'i_loose'}) RETURN i.owner_key") == "marta"
    assert (
        await _scalar(
            seeded,
            "MATCH (i:Item {key:'i_loose'})-[:LOCATED_IN]->() RETURN count(*)",
        )
        == 0
    )

    for check in ("C07_duplicate_open_edges", "C08_assignment_mismatch"):
        assert await GraphRepository(seeded).run_check(check) == [], check


# -- A4: USE item --------------------------------------------------------------


async def test_use_item_sets_last_used_and_writes_observation_event_only(seeded):
    facts_before = await _scalar(seeded, "MATCH (f:Fact) RETURN count(f)")
    tasks_before = await _rows(
        seeded, "MATCH (t:Task) RETURN t.key AS key, t.status AS status ORDER BY t.key"
    )
    gv_before = await _graph_version(seeded)

    result = await _runner(seeded, [_interact("marta", "USE", "i:i_ziola")]).run("marta", 0)
    assert result.report.degraded is False, result.report.errors
    assert result.report.action_type == "INTERACT_WITH"

    item = (await _rows(seeded, "MATCH (i:Item {key:'i_ziola'}) RETURN properties(i) AS props"))[0][
        "props"
    ]
    assert item["last_used_tick"] == 0
    assert item["last_used_by"] == "marta"
    assert item["owner_key"] == "marta"
    assert item["value"] == 3 and item["kind"] == "food"
    assert (
        await _scalar(
            seeded,
            "MATCH (i:Item {key:'i_ziola'})-[:LOCATED_IN]->() WHERE "
            "EXISTS { MATCH (i)-[r:LOCATED_IN]->() WHERE r.valid_to_tick IS NULL } "
            "RETURN count(*)",
        )
        == 0
    )

    event_key = "e_d48:0:marta:use:i_ziola"
    events = await _rows(
        seeded,
        "MATCH (e:Entity:Event {key: $key}) "
        "OPTIONAL MATCH (e)-[:OCCURRED_AT]->(l:Location) "
        "RETURN properties(e) AS props, collect(DISTINCT l.key) AS locations",
        key=event_key,
    )
    assert len(events) == 1
    props = events[0]["props"]
    assert props["kind"] == "observation"
    assert props["visibility"] == "PUBLIC"
    assert "marta" in props["summary"] and "i_ziola" in props["summary"]
    assert events[0]["locations"] == ["rynek"]
    assert (
        await _scalar(
            seeded,
            "MATCH (:Agent {key:'marta'})-[r:PARTICIPATED_IN {role:'actor'}]->(:Event {key:$key}) "
            "RETURN count(r)",
            key=event_key,
        )
        == 1
    )
    # No value/owner/location/fact/task change.
    assert await _scalar(seeded, "MATCH (f:Fact) RETURN count(f)") == facts_before
    assert (
        await _rows(seeded, "MATCH (t:Task) RETURN t.key AS key, t.status AS status ORDER BY t.key")
        == tasks_before
    )
    assert await _graph_version(seeded) == gv_before + 1

    # Replay is a no-op.
    replay = await _runner(seeded, [_interact("marta", "USE", "i:i_ziola")]).run("marta", 0)
    assert replay.report.degraded is False, replay.report.errors
    assert replay.command is None
    assert await _graph_version(seeded) == gv_before + 1
    assert await _scalar(seeded, "MATCH (e:Event {key: $key}) RETURN count(e)", key=event_key) == 1


async def test_use_placed_item_by_another_colocated_agent_and_mismatch_refusal(seeded):
    dropped = await _runner(seeded, [_interact("marta", "DROP", "i:i_ziola")]).run("marta", 0)
    assert dropped.report.degraded is False, dropped.report.errors
    await _move_agent(seeded, "kael", "rynek", 1)
    used = await _runner(seeded, [_interact("kael", "USE", "i:i_ziola")]).run("kael", 1)
    assert used.report.degraded is False, used.report.errors
    assert await _scalar(seeded, "MATCH (i:Item {key:'i_ziola'}) RETURN i.last_used_by") == "kael"
    assert await _scalar(seeded, "MATCH (i:Item {key:'i_ziola'}) RETURN i.last_used_tick") == 1

    # Direct-writer co-location mismatch (actor at karczma, placed item still at rynek).
    await _move_agent(seeded, "marta", "karczma", 2)
    item_version = int(await _scalar(seeded, "MATCH (i:Item {key:'i_ziola'}) RETURN i.version"))
    gv = await _graph_version(seeded)
    writer = Writer(seeded)
    mismatch = ValidatedTurn(
        turn_id="d48:use:mismatch",
        session_id=SESSION,
        tick=2,
        agent_key="marta",
        graph_version=gv,
        expected_versions={"Item:i_ziola": item_version},
        actions=(
            ValidatedAction(
                kind="use_item",
                params={"item_key": "i_ziola", "summary": "marta używa i_ziola"},
            ),
        ),
    )
    with pytest.raises(Conflict) as exc:
        await writer.commit_turn(mismatch)
    assert exc.value.code is ErrorCode.E_NOT_CO_LOCATED
    assert await _scalar(seeded, "MATCH (i:Item {key:'i_ziola'}) RETURN i.last_used_by") == "kael"
    stale = ValidatedTurn(
        turn_id="d48:use:stale",
        session_id=SESSION,
        tick=2,
        agent_key="kael",
        graph_version=gv,
        expected_versions={"Item:i_ziola": 999},
        actions=(
            ValidatedAction(
                kind="use_item",
                params={"item_key": "i_ziola", "summary": "kael używa i_ziola"},
            ),
        ),
    )
    with pytest.raises(Conflict) as stale_exc:
        await writer.commit_turn(stale)
    assert stale_exc.value.code is ErrorCode.E_STALE_SNAPSHOT


# -- A5: PAY_GOLD --------------------------------------------------------------


async def test_pay_gold_debits_credits_both_versions_event_and_never_touches_debt(seeded):
    facts_before = await _scalar(seeded, "MATCH (f:Fact) RETURN count(f)")
    debt_before = await _scalar(seeded, "MATCH (f:Fact {key:'f_seed_debt'}) RETURN f.amount")
    task_before = await _scalar(seeded, "MATCH (t:Task {key:'t_seed_debt'}) RETURN t.status")
    gv_before = await _graph_version(seeded)
    versions_before = {
        row["key"]: row["v"]
        for row in await _rows(
            seeded,
            "MATCH (a:Agent) WHERE a.key IN ['kael','barris'] RETURN a.key AS key, a.version AS v",
        )
    }

    result = await _runner(seeded, [_pay("kael", "barris", 5)]).run("kael", 0)
    assert result.report.degraded is False, result.report.errors
    assert result.report.action_type == "PAY_GOLD"

    gold = {
        row["key"]: row["gold"]
        for row in await _rows(
            seeded,
            "MATCH (a:Agent) WHERE a.key IN ['kael','barris'] RETURN a.key AS key, a.gold AS gold",
        )
    }
    assert gold == {"kael": 9, "barris": 8}
    versions_after = {
        row["key"]: row["v"]
        for row in await _rows(
            seeded,
            "MATCH (a:Agent) WHERE a.key IN ['kael','barris'] RETURN a.key AS key, a.version AS v",
        )
    }
    assert versions_after["kael"] == versions_before["kael"] + 1
    assert versions_after["barris"] == versions_before["barris"] + 1

    event_key = "e_d48:0:kael:pay:barris:5"
    events = await _rows(
        seeded,
        "MATCH (e:Entity:Event {key: $key}) "
        "OPTIONAL MATCH (e)-[:OCCURRED_AT]->(l:Location) "
        "RETURN properties(e) AS props, collect(DISTINCT l.key) AS locations",
        key=event_key,
    )
    assert len(events) == 1
    props = events[0]["props"]
    assert props["kind"] == "trade"
    assert props["visibility"] == "PUBLIC"
    assert "kael" in props["summary"] and "barris" in props["summary"] and "5" in props["summary"]
    assert events[0]["locations"] == ["karczma"]
    participants = await _rows(
        seeded,
        "MATCH (a:Agent)-[r:PARTICIPATED_IN]->(:Event {key: $key}) "
        "RETURN a.key AS agent, r.role AS role ORDER BY a.key",
        key=event_key,
    )
    assert participants == [
        {"agent": "barris", "role": "target"},
        {"agent": "kael", "role": "actor"},
    ]

    # It never touches debt facts, the materialized MA_DŁUG edge or the debt task.
    assert await _scalar(seeded, "MATCH (f:Fact) RETURN count(f)") == facts_before
    assert (
        await _scalar(seeded, "MATCH (f:Fact {key:'f_seed_debt'}) RETURN f.amount") == debt_before
    )
    assert (
        await _scalar(
            seeded,
            "MATCH (:Agent)-[r:`MA_DŁUG` {fact_key:'f_seed_debt'}]->(:Agent) RETURN r.amount",
        )
        == debt_before
    )
    assert (
        await _scalar(seeded, "MATCH (t:Task {key:'t_seed_debt'}) RETURN t.status") == task_before
    )
    assert await _graph_version(seeded) == gv_before + 1

    # Replay same turn: no double debit, no duplicate Event.
    replay = await _runner(seeded, [_pay("kael", "barris", 5)]).run("kael", 0)
    assert replay.report.degraded is False, replay.report.errors
    assert replay.command is None
    assert await _scalar(seeded, "MATCH (a:Agent {key:'kael'}) RETURN a.gold") == 9
    assert await _graph_version(seeded) == gv_before + 1
    assert await _scalar(seeded, "MATCH (e:Event {key: $key}) RETURN count(e)", key=event_key) == 1


async def test_transfer_gold_rechecks_versions_colocation_and_balance_in_graph(seeded):
    writer = Writer(seeded)
    gv = await _graph_version(seeded)
    kael_v = int(await _scalar(seeded, "MATCH (a:Agent {key:'kael'}) RETURN a.version"))
    barris_v = int(await _scalar(seeded, "MATCH (a:Agent {key:'barris'}) RETURN a.version"))

    def turn(
        turn_id: str, expected: dict[str, int], amount: int = 5, to_key: str = "barris"
    ) -> ValidatedTurn:
        return ValidatedTurn(
            turn_id=turn_id,
            session_id=SESSION,
            tick=0,
            agent_key="kael",
            graph_version=gv,
            expected_versions=expected,
            actions=(
                ValidatedAction(
                    kind="transfer_gold",
                    params={"to_key": to_key, "amount": amount},
                ),
            ),
        )

    # Stale payer and stale recipient versions both surface as E_STALE_SNAPSHOT.
    with pytest.raises(Conflict) as payer_stale:
        await writer.commit_turn(
            turn("d48:pay:stale-payer", {"Agent:kael": 999, "Agent:barris": barris_v})
        )
    assert payer_stale.value.code is ErrorCode.E_STALE_SNAPSHOT
    with pytest.raises(Conflict) as recipient_stale:
        await writer.commit_turn(
            turn("d48:pay:stale-recipient", {"Agent:kael": kael_v, "Agent:barris": 999})
        )
    assert recipient_stale.value.code is ErrorCode.E_STALE_SNAPSHOT
    assert await _scalar(seeded, "MATCH (a:Agent {key:'kael'}) RETURN a.gold") == 14
    assert await _scalar(seeded, "MATCH (a:Agent {key:'barris'}) RETURN a.gold") == 3

    # Balance re-check in the committed graph (999 > 14) refuses with E_GOLD_INSUFFICIENT.
    with pytest.raises(Conflict) as broke:
        await writer.commit_turn(
            turn(
                "d48:pay:insufficient", {"Agent:kael": kael_v, "Agent:barris": barris_v}, amount=999
            )
        )
    assert broke.value.code is ErrorCode.E_GOLD_INSUFFICIENT
    assert await _scalar(seeded, "MATCH (a:Agent {key:'kael'}) RETURN a.gold") == 14

    # Co-location re-check in the committed graph: move barris, use fresh versions.
    await _move_agent(seeded, "barris", "rynek", 1)
    gv2 = await _graph_version(seeded)
    kael_v2 = int(await _scalar(seeded, "MATCH (a:Agent {key:'kael'}) RETURN a.version"))
    barris_v2 = int(await _scalar(seeded, "MATCH (a:Agent {key:'barris'}) RETURN a.version"))
    far_turn = ValidatedTurn(
        turn_id="d48:pay:far",
        session_id=SESSION,
        tick=1,
        agent_key="kael",
        graph_version=gv2,
        expected_versions={"Agent:kael": kael_v2, "Agent:barris": barris_v2},
        actions=(ValidatedAction(kind="transfer_gold", params={"to_key": "barris", "amount": 1}),),
    )
    with pytest.raises(Conflict) as far:
        await writer.commit_turn(far_turn)
    assert far.value.code is ErrorCode.E_NOT_CO_LOCATED
    assert await _scalar(seeded, "MATCH (a:Agent {key:'kael'}) RETURN a.gold") == 14
    assert await _scalar(seeded, "MATCH (a:Agent {key:'barris'}) RETURN a.gold") == 3


async def test_pay_gold_semantic_refusals_degrade_typed(seeded):
    # All three attempts repeat an insufficient payment: repairable semantic refusal, no write.
    gv_before = await _graph_version(seeded)
    payload = _pay("barris", "kael", 5)  # barris has gold 3
    result = await _runner(seeded, [payload, payload, payload]).run("barris", 0)
    assert result.report.degraded is True
    assert str(result.report.fallback_reason).startswith(ErrorCode.E_GOLD_INSUFFICIENT.value)
    assert await _graph_version(seeded) == gv_before
    assert await _scalar(seeded, "MATCH (a:Agent {key:'barris'}) RETURN a.gold") == 3


# -- A5/A6: delivery requirement, guard and real flow --------------------------


async def test_delivery_task_success_requires_item_at_location_and_stale_is_stale_snapshot(seeded):
    begun = await _runner(seeded, [_task("marta", "t_seed_herbs", "BEGIN_TASK")]).run("marta", 0)
    assert begun.report.degraded is False, begun.report.errors
    assert (
        await _scalar(seeded, "MATCH (t:Task {key:'t_seed_herbs'}) RETURN t.status")
        == "in_progress"
    )

    # Wrong: i_ziola is still carried by marta, not placed at rynek.
    gv_before = await _graph_version(seeded)
    # D51 I6: the snapshot precheck is repairable, so all three attempts repeat the refusal.
    refused = await _runner(
        seeded, [_task("marta", "t_seed_herbs", "COMPLETE_TASK", "SUCCESS")] * 3
    ).run("marta", 1)
    assert refused.report.degraded is True
    assert str(refused.report.fallback_reason).startswith(ErrorCode.E_TASK_REQUIREMENT_UNMET.value)
    assert (
        await _scalar(seeded, "MATCH (t:Task {key:'t_seed_herbs'}) RETURN t.status")
        == "in_progress"
    )
    assert await _graph_version(seeded) == gv_before

    dropped = await _runner(seeded, [_interact("marta", "DROP", "i:i_ziola")]).run("marta", 2)
    assert dropped.report.degraded is False, dropped.report.errors

    # Guard result empty (requirement met), stale task version -> E_STALE_SNAPSHOT precedence.
    task_v = int(await _scalar(seeded, "MATCH (t:Task {key:'t_seed_herbs'}) RETURN t.version"))
    gv2 = await _graph_version(seeded)
    stale = ValidatedTurn(
        turn_id="d48:deliver:stale",
        session_id=SESSION,
        tick=3,
        agent_key="marta",
        graph_version=gv2,
        expected_versions={"Task:t_seed_herbs": 999},
        actions=(
            ValidatedAction(
                kind="update_task",
                params={
                    "task_key": "t_seed_herbs",
                    "status": "done",
                    "progress": 1.0,
                    "from_status": "in_progress",
                    "to_status": "done",
                    "requires_settled": True,
                    "summary": "task SUCCESS",
                },
            ),
        ),
    )
    with pytest.raises(Conflict) as stale_exc:
        await Writer(seeded).commit_turn(stale)
    assert stale_exc.value.code is ErrorCode.E_STALE_SNAPSHOT
    assert task_v >= 1

    # Now the item sits at rynek: SUCCESS closes the task.
    closed = await _runner(
        seeded, [_task("marta", "t_seed_herbs", "COMPLETE_TASK", "SUCCESS")]
    ).run("marta", 3)
    assert closed.report.degraded is False, closed.report.errors
    task = (
        await _rows(seeded, "MATCH (t:Task {key:'t_seed_herbs'}) RETURN properties(t) AS props")
    )[0]["props"]
    assert task["status"] == "done" and task["progress"] == 1.0
    assert (
        await _scalar(
            seeded,
            "MATCH (e:Event)-[:UPDATES]->(:Task {key:'t_seed_herbs'}) RETURN count(e)",
        )
        == 1
    )


async def test_delivery_wrong_location_refuses_and_partial_is_unchanged(seeded):
    await _move_agent(seeded, "marta", "karczma", 0)
    begun = await _runner(seeded, [_task("marta", "t_seed_herbs", "BEGIN_TASK")]).run("marta", 1)
    assert begun.report.degraded is False, begun.report.errors
    dropped = await _runner(seeded, [_interact("marta", "DROP", "i:i_ziola")]).run("marta", 2)
    assert dropped.report.degraded is False, dropped.report.errors
    assert (
        await _scalar(
            seeded,
            "MATCH (i:Item {key:'i_ziola'})-[r:LOCATED_IN]->(l:Location) "
            "WHERE r.valid_to_tick IS NULL RETURN l.key",
        )
        == "karczma"
    )

    # Item is placed, but at karczma, not the task's location rynek.
    # D51 I6: the snapshot precheck is repairable, so all three attempts repeat the refusal.
    wrong = await _runner(
        seeded, [_task("marta", "t_seed_herbs", "COMPLETE_TASK", "SUCCESS")] * 3
    ).run("marta", 3)
    assert wrong.report.degraded is True
    assert str(wrong.report.fallback_reason).startswith(ErrorCode.E_TASK_REQUIREMENT_UNMET.value)
    assert (
        await _scalar(seeded, "MATCH (t:Task {key:'t_seed_herbs'}) RETURN t.status")
        == "in_progress"
    )

    # FAILED/PARTIAL bypass the delivery guard and behave as today.
    partial = await _runner(
        seeded, [_task("marta", "t_seed_herbs", "COMPLETE_TASK", "PARTIAL")]
    ).run("marta", 4)
    assert partial.report.degraded is False, partial.report.errors
    assert await _scalar(seeded, "MATCH (t:Task {key:'t_seed_herbs'}) RETURN t.status") == "failed"


async def test_task_without_delivery_requirement_closes_on_success(seeded):
    async with seeded.session() as session:
        await session.run(
            "MATCH (t:Task {key:'t_seed_roof'}), (a:Agent {key:'marta'}) "
            "SET t.assignee_key = 'marta' "
            "MERGE (a)-[r:ASSIGNED_TO]->(t) "
            "SET r.role='assignee', r.assigned_tick=0, r.valid_from_tick=0, "
            "r.valid_to_tick=NULL, r.source='world_init', r.version=1"
        )
    begun = await _runner(seeded, [_task("marta", "t_seed_roof", "BEGIN_TASK")]).run("marta", 0)
    assert begun.report.degraded is False, begun.report.errors
    closed = await _runner(seeded, [_task("marta", "t_seed_roof", "COMPLETE_TASK", "SUCCESS")]).run(
        "marta", 1
    )
    assert closed.report.degraded is False, closed.report.errors
    assert await _scalar(seeded, "MATCH (t:Task {key:'t_seed_roof'}) RETURN t.status") == "done"


async def test_fixture_delivery_refs_resolve_after_seed(seeded):
    fixture = WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))
    item_keys = {item.key for item in fixture.items}
    location_keys = {loc.key for loc in fixture.locations}
    for task in fixture.tasks:
        if task.deliver_item is not None:
            assert task.deliver_item in item_keys and task.location in location_keys
    row = (
        await _rows(
            seeded,
            "MATCH (t:Task {key:'t_seed_herbs'}) RETURN t.location_key AS loc, "
            "t.deliver_item AS item",
        )
    )[0]
    assert row == {"loc": "rynek", "item": "i_ziola"}
    assert await _scalar(
        seeded,
        "MATCH (:Agent {key:'marta'})-[r:KNOWS]->(:Agent {key:'kael'}) "
        "RETURN [r.trust, r.affinity, r.since_tick]",
    ) == [0.2, 0.3, 0]
