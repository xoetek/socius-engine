"""D62 integration: writer guard diagnostics (D2) and T7 ownership consistency (D4).

Each test drives the real Writer / Gatekeeper against seeded Neo4j and asserts the exact
(guard, node, expected, actual) tuple that reaches the refusal, plus the D4 ownership identity.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from socius_engine.domain import (
    AgentDecision,
    Conflict,
    ErrorCode,
    TurnRejected,
    ValidatedAction,
    ValidatedTurn,
)
from socius_engine.graph import GraphRAGRetriever, GraphRepository
from socius_engine.graph.snapshot import LockToken
from socius_engine.graph.writer import Writer
from socius_engine.inference import MockInference
from socius_engine.orchestrator import (
    ActionExecutor,
    ContextBuilder,
    TransactionGatekeeper,
    TurnRunner,
)

SESSION = "d62"


def _payload(agent: str, action: dict[str, object]) -> str:
    return json.dumps(
        {
            "schema_version": "1.0",
            "decision_id": "00000000-0000-4000-8000-000000000001",
            "session_id": SESSION,
            "tick_id": 0,
            "agent_id": agent,
            "context_id": "00000000-0000-4000-8000-000000000002",
            "action": action,
            "rationale": "działanie",
        },
        ensure_ascii=False,
    )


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


def _wait(agent: str) -> str:
    return _payload(agent, {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"})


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


async def _set_task_condition(
    driver: Any,
    task: str,
    *,
    kind: str,
    agent: str | None = None,
    item: str | None = None,
    location: str | None = None,
    fact: str | None = None,
    amount: int | None = None,
) -> None:
    async with driver.session() as session:
        await session.run(
            "MATCH (t:Task {key: $task}) SET "
            "t.condition_kind=$kind, t.condition_agent=$agent, t.condition_item=$item, "
            "t.condition_location=$location, t.condition_fact=$fact, "
            "t.condition_amount=$amount",
            task=task,
            kind=kind,
            agent=agent,
            item=item,
            location=location,
            fact=fact,
            amount=amount,
        )


def _idle_turn(
    agent: str,
    tick: int,
    graph_version: int,
    *,
    turn_id: str,
    expected_agent_version: int,
    strict: bool = True,
) -> ValidatedTurn:
    return ValidatedTurn(
        turn_id=turn_id,
        session_id=SESSION,
        tick=tick,
        agent_key=agent,
        graph_version=graph_version,
        expected_versions={f"Agent:{agent}": expected_agent_version},
        strict_graph_version=strict,
        actions=(ValidatedAction(kind="idle", params={"summary": f"{agent} czeka"}),),
    )


async def _commit_idle(
    driver: Any,
    agent: str = "kael",
    tick: int = 0,
    *,
    turn_id: str = "d62:idle:bump",
) -> Any:
    gv = await _graph_version(driver)
    agent_version = int(
        await _scalar(driver, "MATCH (a:Agent {key: $k}) RETURN a.version", k=agent)
    )
    return await Writer(driver).commit_turn(
        _idle_turn(
            agent,
            tick,
            gv,
            turn_id=turn_id,
            expected_agent_version=agent_version,
        ),
        lease_owner="worker-0",
    )


def _update_task_turn(
    task: str,
    task_version: int,
    graph_version: int,
    *,
    tick: int = 5,
    agent: str = "marta",
    turn_id: str | None = None,
) -> ValidatedTurn:
    return ValidatedTurn(
        turn_id=turn_id or f"d62:guard:{task}:{tick}",
        session_id=SESSION,
        tick=tick,
        agent_key=agent,
        graph_version=graph_version,
        expected_versions={f"Task:{task}": task_version},
        actions=(
            ValidatedAction(
                kind="update_task",
                params={
                    "task_key": task,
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


# -- D62-D4: T7 ownership consistency ------------------------------------------


async def test_d4_claim_sets_owner_identity_for_placed_and_unplaced_items(seeded):
    seeded_item = (
        await _rows(
            seeded,
            "MATCH (i:Entity:Item {key:'i_noz'}) "
            "RETURN i.owner_key AS owner_key, i.owner_id AS owner_id, i.visibility AS visibility",
        )
    )[0]
    assert seeded_item == {
        "owner_key": "barris",
        "owner_id": "barris",
        "visibility": "OWNER",
    }

    # Placed item: barris drops i_noz at karczma, then co-located kael claims it.
    dropped = await _runner(seeded, [_interact("barris", "DROP", "i:i_noz")]).run("barris", 0)
    assert dropped.report.degraded is False, dropped.report.errors
    claimed_placed = await _runner(seeded, [_interact("kael", "TAKE", "i:i_noz")]).run("kael", 1)
    assert claimed_placed.report.degraded is False, claimed_placed.report.errors
    placed_item = (
        await _rows(
            seeded,
            "MATCH (i:Item {key:'i_noz'}) "
            "RETURN i.owner_key AS owner_key, i.owner_id AS owner_id, i.visibility AS visibility",
        )
    )[0]
    assert placed_item == {"owner_key": "kael", "owner_id": "kael", "visibility": "OWNER"}
    assert (
        await _scalar(
            seeded,
            "MATCH (i:Item {key:'i_noz'})-[r:LOCATED_IN]->(:Location) "
            "WHERE r.valid_to_tick IS NULL RETURN count(r)",
        )
        == 0
    )

    # Unplaced item: a loose PUBLIC item claimed via Writer gets the same owner identity.
    async with seeded.session() as session:
        await session.run(
            "MERGE (i:Entity:Item {key:'i_loose'}) "
            "SET i.label='Item', i.name='luźny', i.kind='tool', i.value=1, i.portable=true, "
            "i.visibility='PUBLIC', i.version=1, i.source='world_init', i.confidence=1.0, "
            "i.schema_version=1, i.created_tick=0, i.updated_tick=0, "
            "i.owner_key=NULL, i.owner_id=NULL"
        )
    gv = await _graph_version(seeded)
    unplaced = await Writer(seeded).commit_turn(
        ValidatedTurn(
            turn_id="d62:take:loose",
            session_id=SESSION,
            tick=2,
            agent_key="marta",
            graph_version=gv,
            expected_versions={"Item:i_loose": 1},
            actions=(ValidatedAction(kind="item_claim", params={"item_key": "i_loose"}),),
        )
    )
    assert unplaced.replayed is False
    loose_item = (
        await _rows(
            seeded,
            "MATCH (i:Item {key:'i_loose'}) "
            "RETURN i.owner_key AS owner_key, i.owner_id AS owner_id, i.visibility AS visibility",
        )
    )[0]
    assert loose_item == {"owner_key": "marta", "owner_id": "marta", "visibility": "OWNER"}
    assert (
        await _scalar(seeded, "MATCH (i:Item {key:'i_loose'})-[:LOCATED_IN]->() RETURN count(*)")
        == 0
    )

    repo = GraphRepository(seeded)
    for check in (
        "C07_duplicate_open_edges",
        "C08_assignment_mismatch",
        "C12_visibility_null",
    ):
        assert await repo.run_check(check) == [], check


# -- D62-D2: guard diagnostics per guard kind ----------------------------------


async def test_d2_graph_version_guards_name_g3_and_g4(seeded):
    bumped = await _commit_idle(seeded, "kael", tick=0, turn_id="d62:gv:bump")
    assert bumped.graph_version_after == 1
    writer = Writer(seeded)

    # G3: strict graph_version is stale after the other commit moved it 0 -> 1.
    stale = _idle_turn(
        "barris",
        0,
        0,
        turn_id="d62:g3:stale",
        expected_agent_version=1,
    )
    with pytest.raises(Conflict) as g3_exc:
        await writer.commit_turn(stale, lease_owner="worker-0")
    g3 = g3_exc.value
    assert g3.code is ErrorCode.E_STALE_SNAPSHOT
    assert g3.guard == "G3"
    assert g3.node == "graph_version"
    assert g3.details["expected"] == 0
    assert isinstance(g3.details["actual"], int)
    assert g3.details["actual"] == 1

    # G4: non-strict graph_version above the committed marker fails the monotonic guard.
    ahead = _idle_turn(
        "barris",
        0,
        5,
        turn_id="d62:g4:ahead",
        expected_agent_version=1,
        strict=False,
    )
    with pytest.raises(Conflict) as g4_exc:
        await writer.commit_turn(ahead, lease_owner="worker-0")
    g4 = g4_exc.value
    assert g4.code is ErrorCode.E_STALE_SNAPSHOT
    assert g4.guard == "G4"
    assert g4.node == "graph_version"
    assert g4.details["expected"] == 5
    assert isinstance(g4.details["actual"], int)
    assert g4.details["actual"] == 1


async def test_d2_lease_guard_names_expected_and_actual_holder(seeded):
    async with seeded.session() as session:
        await session.run(
            "MATCH (a:Agent {key:'kael'}) "
            "SET a.lease_owner = 'other-holder', a.lease_expires_tick = 1000"
        )
    gv = await _graph_version(seeded)
    agent_version = int(await _scalar(seeded, "MATCH (a:Agent {key:'kael'}) RETURN a.version"))
    turn = _idle_turn(
        "kael",
        0,
        gv,
        turn_id="d62:lease:held",
        expected_agent_version=agent_version,
    )
    with pytest.raises(Conflict) as exc_info:
        await Writer(seeded).commit_turn(turn, lease_owner="worker-0")
    conflict = exc_info.value
    assert conflict.code is ErrorCode.E_LEASE_HELD
    assert conflict.guard == "lease"
    assert conflict.node == "kael"
    assert conflict.details["expected"] == "worker-0"
    assert conflict.details["actual"] == "other-holder"
    assert conflict.details["holder"] == "other-holder"


async def test_d2_node_cas_guard_names_item_and_versions(seeded):
    item_version = int(await _scalar(seeded, "MATCH (i:Item {key:'i_noz'}) RETURN i.version"))
    gv = await _graph_version(seeded)
    turn = ValidatedTurn(
        turn_id="d62:cas:item",
        session_id=SESSION,
        tick=0,
        agent_key="barris",
        graph_version=gv,
        expected_versions={"Item:i_noz": 999},
        actions=(
            ValidatedAction(
                kind="drop_item",
                params={"item_key": "i_noz", "summary": "stale"},
            ),
        ),
    )
    with pytest.raises(Conflict) as exc_info:
        await Writer(seeded).commit_turn(turn, lease_owner="worker-0")
    conflict = exc_info.value
    assert conflict.code is ErrorCode.E_STALE_SNAPSHOT
    assert conflict.guard == "node_cas"
    assert conflict.node == "i_noz"
    assert conflict.details["expected"] == 999
    assert isinstance(conflict.details["actual"], int)
    assert conflict.details["actual"] != 999
    assert await _scalar(seeded, "MATCH (i:Item {key:'i_noz'}) RETURN i.version") == item_version


async def test_d2_task_settled_guard_names_settled_and_unsettled(seeded):
    gv = await _graph_version(seeded)
    task_version = int(await _scalar(seeded, "MATCH (t:Task {key:'t_seed_debt'}) RETURN t.version"))
    turn = _update_task_turn(
        "t_seed_debt",
        task_version,
        gv,
        tick=5,
        agent="kael",
        turn_id="d62:settled:debt",
    )
    with pytest.raises(Conflict) as exc_info:
        await Writer(seeded).commit_turn(turn)
    conflict = exc_info.value
    assert conflict.code is ErrorCode.E_TASK_ILLEGAL_TRANSITION
    assert conflict.guard == "task_settled_guard"
    assert conflict.node == "t_seed_debt"
    assert conflict.details["expected"] == "settled"
    assert conflict.details["actual"] == "unsettled"


@pytest.mark.parametrize(
    ("kind", "condition"),
    [
        ("at", {"agent": "marta", "location": "karczma"}),
        ("item_at", {"item": "i_ziola", "location": "rynek"}),
        ("item_owned", {"item": "i_ziola", "agent": "kael"}),
        ("debt_amount", {"fact": "f_seed_debt", "amount": 0}),
    ],
)
async def test_d2_condition_guards_name_kind_and_met_unmet(seeded, kind, condition):
    await _set_task_condition(seeded, "t_seed_herbs", kind=kind, **condition)
    gv = await _graph_version(seeded)
    task_version = int(
        await _scalar(seeded, "MATCH (t:Task {key:'t_seed_herbs'}) RETURN t.version")
    )
    turn = _update_task_turn(
        "t_seed_herbs",
        task_version,
        gv,
        tick=5,
        agent="marta",
        turn_id=f"d62:condition:{kind}",
    )
    with pytest.raises(Conflict) as exc_info:
        await Writer(seeded).commit_turn(turn)
    conflict = exc_info.value
    assert conflict.code is ErrorCode.E_TASK_REQUIREMENT_UNMET
    assert conflict.guard == f"condition_{kind}"
    assert conflict.node == "t_seed_herbs"
    assert conflict.details["expected"] == "met"
    assert conflict.details["actual"] == "unmet"


async def test_d2_item_colocation_guard_names_item(seeded):
    gv = await _graph_version(seeded)
    item_version = int(await _scalar(seeded, "MATCH (i:Item {key:'i_noz'}) RETURN i.version"))
    drop = ValidatedTurn(
        turn_id="d62:coloc:drop",
        session_id=SESSION,
        tick=0,
        agent_key="barris",
        graph_version=gv,
        expected_versions={"Item:i_noz": item_version},
        actions=(
            ValidatedAction(
                kind="drop_item",
                params={"item_key": "i_noz", "summary": "barris upuszcza nóż"},
            ),
        ),
    )
    dropped = await Writer(seeded).commit_turn(drop, lease_owner="worker-0")
    assert dropped.replayed is False

    await _move_agent(seeded, "barris", "rynek", 1)
    gv2 = await _graph_version(seeded)
    placed_version = int(await _scalar(seeded, "MATCH (i:Item {key:'i_noz'}) RETURN i.version"))
    for action_kind, turn_id, params in (
        ("item_claim", "d62:coloc:claim", {"item_key": "i_noz"}),
        (
            "use_item",
            "d62:coloc:use",
            {"item_key": "i_noz", "summary": "barris używa i_noz"},
        ),
    ):
        turn = ValidatedTurn(
            turn_id=turn_id,
            session_id=SESSION,
            tick=2,
            agent_key="barris",
            graph_version=gv2,
            expected_versions={"Item:i_noz": placed_version},
            actions=(ValidatedAction(kind=action_kind, params=params),),
        )
        with pytest.raises(Conflict) as exc_info:
            await Writer(seeded).commit_turn(turn, lease_owner="worker-0")
        conflict = exc_info.value
        assert conflict.code is ErrorCode.E_NOT_CO_LOCATED
        assert conflict.guard == "colocation"
        assert conflict.node == "i_noz"
        assert conflict.details["expected"] == "co_located"
        assert conflict.details["actual"] == "not_co_located"


async def test_d2_gold_transfer_guards_name_colocation_and_balance(seeded):
    writer = Writer(seeded)
    gv = await _graph_version(seeded)
    agent_versions = {
        str(row["key"]): int(row["version"])
        for row in await _rows(
            seeded,
            "MATCH (a:Agent) WHERE a.key IN ['kael','barris','marta'] "
            "RETURN a.key AS key, a.version AS version",
        )
    }

    # kael (karczma) -> marta (rynek) is not co-located in the seeded world.
    far = ValidatedTurn(
        turn_id="d62:gold:far",
        session_id=SESSION,
        tick=0,
        agent_key="kael",
        graph_version=gv,
        expected_versions={
            "Agent:kael": agent_versions["kael"],
            "Agent:marta": agent_versions["marta"],
        },
        actions=(
            ValidatedAction(
                kind="transfer_gold",
                params={"to_key": "marta", "amount": 5},
            ),
        ),
    )
    with pytest.raises(Conflict) as far_exc:
        await writer.commit_turn(far, lease_owner="worker-0")
    conflict = far_exc.value
    assert conflict.code is ErrorCode.E_NOT_CO_LOCATED
    assert conflict.guard == "colocation"
    assert conflict.node == "marta"
    assert conflict.details["expected"] == "co_located"
    assert conflict.details["actual"] == "not_co_located"

    # kael (14 gold) -> co-located barris for 999 exceeds the payer balance.
    broke = ValidatedTurn(
        turn_id="d62:gold:broke",
        session_id=SESSION,
        tick=0,
        agent_key="kael",
        graph_version=gv,
        expected_versions={
            "Agent:kael": agent_versions["kael"],
            "Agent:barris": agent_versions["barris"],
        },
        actions=(
            ValidatedAction(
                kind="transfer_gold",
                params={"to_key": "barris", "amount": 999},
            ),
        ),
    )
    with pytest.raises(Conflict) as broke_exc:
        await writer.commit_turn(broke, lease_owner="worker-0")
    conflict = broke_exc.value
    assert conflict.code is ErrorCode.E_GOLD_INSUFFICIENT
    assert conflict.guard == "gold_balance"
    assert conflict.node == "kael"
    assert conflict.details["expected"] == 999
    assert isinstance(conflict.details["actual"], int)
    assert conflict.details["actual"] == 14
    assert await _scalar(seeded, "MATCH (a:Agent {key:'kael'}) RETURN a.gold") == 14


# -- D62-D2: Gatekeeper turns the Writer Conflict into a typed TurnRejected ----


async def test_d2_gatekeeper_wraps_g3_conflict_into_turn_rejected(seeded):
    repo = GraphRepository(seeded)
    retriever = GraphRAGRetriever(repo)
    ctx = await retriever.retrieve("barris", 0, depth=2, allowed_visibility=("PUBLIC",))
    decision = AgentDecision.model_validate(json.loads(_wait("barris")))
    await _commit_idle(seeded, "kael", tick=0, turn_id="d62:gk:g3:bump")
    gatekeeper = TransactionGatekeeper(repo, Writer(seeded))
    with pytest.raises(TurnRejected) as exc_info:
        await gatekeeper.commit_turn(ctx, decision, strict_graph_version=True)
    exc = exc_info.value
    assert exc.code is ErrorCode.E_STALE_SNAPSHOT
    assert exc.guard == "G3"
    assert exc.node == "graph_version"
    assert exc.expected == ctx.graph_version
    assert isinstance(exc.actual, int)
    assert exc.actual == ctx.graph_version + 1


async def test_d2_gatekeeper_wraps_node_cas_conflict_into_turn_rejected(seeded):
    repo = GraphRepository(seeded)
    retriever = GraphRAGRetriever(repo)
    ctx = await retriever.retrieve("barris", 0, depth=2, allowed_visibility=("PUBLIC",))
    tokens = dict(ctx.lock_tokens)
    assert "Item:i_noz" in tokens
    tokens["Item:i_noz"] = LockToken(version=999, updated_tick=0, writer_turn_id=None)
    stale_ctx = ctx.model_copy(update={"lock_tokens": tokens})
    decision = AgentDecision.model_validate(json.loads(_interact("barris", "DROP", "i:i_noz")))
    gatekeeper = TransactionGatekeeper(repo, Writer(seeded))
    with pytest.raises(TurnRejected) as exc_info:
        await gatekeeper.commit_turn(stale_ctx, decision, strict_graph_version=True)
    exc = exc_info.value
    assert exc.code is ErrorCode.E_STALE_SNAPSHOT
    assert exc.guard == "node_cas"
    assert exc.node == "i_noz"
    assert exc.expected == 999
    assert isinstance(exc.actual, int)
    assert exc.actual != 999
