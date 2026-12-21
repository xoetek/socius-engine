"""D23 acceptance (A1–A4) against a real Neo4j: a payment that moves ownership and closes a debt.

The predicate is engine code, not a model claim: these tests drive the same ``TurnRunner`` and
``TransactionGatekeeper`` the product uses, then read the committed graph directly. No test asserts
that the model *chose* to pay (A6 measures that); they assert that when it does, the world changes
and the closure is verifiable and replayable.
"""

from __future__ import annotations

import json
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path

import pytest

from socius_engine.domain import (
    Conflict,
    ErrorCode,
    ObservationEvent,
    TickReport,
    ValidatedAction,
    ValidatedTurn,
    WorldFixture,
)
from socius_engine.graph import (
    GraphRAGRetriever,
    GraphRepository,
    MigrationRunner,
    load_fixture,
)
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
sys.path.insert(0, str(WORLD.parents[1]))

from benchmarks.harness.metrics import outcome_from_reports, scenario_effects  # noqa: E402


def _payload(agent: str, action: dict[str, object], *, task: str | None = None) -> str:
    payload: dict[str, object] = {
        "schema_version": "1.0",
        "decision_id": "00000000-0000-4000-8000-000000000001",
        "session_id": "s",
        "tick_id": 0,
        "agent_id": agent,
        "context_id": "00000000-0000-4000-8000-000000000002",
        "action": action,
        "rationale": "rozliczam dług",
    }
    if task is not None:
        payload["task_ref"] = {"task_id": task, "title": "dług", "status": "open"}
    return json.dumps(payload, ensure_ascii=False)


def _give(agent: str, item: str) -> str:
    return _payload(
        agent,
        {"type": "INTERACT_WITH", "target_object_id": item, "verb": "GIVE", "rationale": "płacę"},
    )


def _task(agent: str, task: str, kind: str, outcome: str = "SUCCESS") -> str:
    action: dict[str, object] = {"type": kind, "task_id": task, "rationale": "praca"}
    if kind == "COMPLETE_TASK":
        action["outcome"] = outcome
    return _payload(agent, action, task=task)


def _runner(driver, responses: list[str]) -> TurnRunner:
    repo = GraphRepository(driver)
    return TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=MockInference(responses),
        gatekeeper=TransactionGatekeeper(repo, Writer(driver)),
        executor=ActionExecutor(),
        context_builder=ContextBuilder(budget_tokens=1200),
        session_id="d23",
    )


async def _scalar(driver, query: str, **params: object) -> object:
    async with driver.session() as session:
        record = await (await session.run(query, **params)).single()
    assert record is not None, query
    return record[0]


async def _task_status(driver, key: str = "t_seed_debt") -> str:
    return str(await _scalar(driver, "MATCH (t:Task {key:$k}) RETURN t.status", k=key))


async def _fact_amount(driver, key: str = "f_seed_debt") -> int:
    return int(await _scalar(driver, "MATCH (f:Fact {key:$k}) RETURN f.amount", k=key))


async def _item_owner(driver, key: str = "i_mieszec") -> str:
    return str(await _scalar(driver, "MATCH (i:Item {key:$k}) RETURN i.owner_key", k=key))


async def test_give_transfers_the_coin_and_the_commit_closes_the_debt(seeded):
    """A1+A2+A3: one GIVE moves ownership, zeros the fact and closes the task in the same commit."""
    runner = _runner(seeded, [_give("barris", "i_mieszec")])
    result = await runner.run("barris", 0)
    assert result.report.degraded is False, result.report.errors
    assert result.report.action_type == "INTERACT_WITH"

    assert await _item_owner(seeded) == "kael"
    assert await _fact_amount(seeded) == 0
    assert await _task_status(seeded) == "done"

    # The closed OWNS edge keeps the transfer's history and only one open edge remains.
    open_owners = await _scalar(
        seeded,
        "MATCH (a:Agent)-[r:OWNS]->(i:Item {key:'i_mieszec'}) WHERE r.valid_to_tick IS NULL "
        "RETURN collect(a.key)",
    )
    assert open_owners == ["kael"]
    assert (
        await _scalar(
            seeded,
            "MATCH (a:Agent)-[r:OWNS]->(i:Item {key:'i_mieszec'}) RETURN count(r) AS c",
        )
        == 2
    )
    # A3: the fact and the materialized MA_DŁUG projection agree — no contradictory record.
    assert (
        await _scalar(
            seeded,
            "MATCH (:Agent)-[r:`MA_DŁUG` {fact_key:'f_seed_debt'}]->(:Agent) RETURN r.amount",
        )
        == 0
    )
    # The transition is an engine fact with an UPDATES record, not a COMPLETE_TASK claim.
    assert await _scalar(
        seeded,
        "MATCH (t:Task {key:'t_seed_debt'})<-[u:UPDATES]-(e:Event) "
        "RETURN [u.from_status, u.to_status, e.source]",
    ) == ["open", "done", "system"]


async def test_a_partial_payment_decrements_the_fact_without_closing(seeded):
    """A3: a coin worth less than the debt pays what it can; the task stays open."""
    async with seeded.session() as session:
        await session.run("MATCH (i:Item {key:'i_mieszec'}) SET i.value = 2")
    runner = _runner(seeded, [_give("barris", "i_mieszec")])
    result = await runner.run("barris", 0)
    assert result.report.degraded is False, result.report.errors
    assert await _item_owner(seeded) == "kael"
    assert await _fact_amount(seeded) == 18  # 20 minus the coin's value 2
    assert await _task_status(seeded) == "open"
    assert (
        await _scalar(seeded, "MATCH (i:Item {key:'i_mieszec'}) RETURN i.value")
        == 0  # consumed, so a returned coin cannot pay twice
    )
    assert (
        await _scalar(
            seeded,
            "MATCH (:Agent)-[r:`MA_DŁUG` {fact_key:'f_seed_debt'}]->(:Agent) RETURN r.amount",
        )
        == 18
    )


async def test_a_weapon_transfer_does_not_pay_the_debt(seeded):
    """Only a money item settles; the knife moves ownership and the fact stays 20."""
    runner = _runner(seeded, [_give("barris", "i_noz")])
    result = await runner.run("barris", 0)
    assert result.report.degraded is False, result.report.errors
    assert await _item_owner(seeded, "i_noz") == "kael"
    assert await _fact_amount(seeded) == 20
    assert await _task_status(seeded) == "open"


async def test_a_returned_coin_cannot_pay_the_debt_twice(seeded):
    """The payment consumes the coin's value, so give -> return -> give pays once."""
    async with seeded.session() as session:
        await session.run("MATCH (i:Item {key:'i_mieszec'}) SET i.value = 5")
    first = await _runner(seeded, [_give("barris", "i_mieszec")]).run("barris", 0)
    assert first.report.degraded is False, first.report.errors
    assert await _fact_amount(seeded) == 15
    back = await _runner(seeded, [_give("kael", "i_mieszec")]).run("kael", 1)
    assert back.report.degraded is False, back.report.errors
    again = await _runner(seeded, [_give("barris", "i_mieszec")]).run("barris", 2)
    assert again.report.degraded is False, again.report.errors
    assert await _fact_amount(seeded) == 15
    assert await _task_status(seeded) == "open"


async def test_a_complete_task_alone_never_closes_the_debt(seeded):
    """A2: the same task closes only after the predicate holds; before it, the turn is rejected."""
    begun = await _runner(seeded, [_task("kael", "t_seed_debt", "BEGIN_TASK")]).run("kael", 0)
    assert begun.report.degraded is False, begun.report.errors
    assert await _task_status(seeded) == "in_progress"

    gv_before = await _scalar(seeded, "MATCH (w:_WorldState {key:'world'}) RETURN w.graph_version")
    # One turn per agent per tick: the same (agent, tick) would reuse the turn_id and be a no-op.
    claimed = await _runner(seeded, [_task("kael", "t_seed_debt", "COMPLETE_TASK", "SUCCESS")]).run(
        "kael", 1
    )
    assert claimed.report.degraded is True
    assert str(claimed.report.fallback_reason).startswith("E_TASK_ILLEGAL_TRANSITION")
    assert await _task_status(seeded) == "in_progress"
    assert (
        await _scalar(seeded, "MATCH (w:_WorldState {key:'world'}) RETURN w.graph_version")
        == gv_before
    )

    paid = await _runner(seeded, [_give("barris", "i_mieszec")]).run("barris", 2)
    assert paid.report.degraded is False, paid.report.errors
    assert await _task_status(seeded) == "done"
    assert await _fact_amount(seeded) == 0

    # Once terminal, a COMPLETE_TASK is rejected by the ordinary FSM path (no resurrection); the
    # semantic validator is retryable, so give the repair loop its budget of identical responses.
    late = await _runner(
        seeded, [_task("kael", "t_seed_debt", "COMPLETE_TASK", "SUCCESS")] * 3
    ).run("kael", 3)
    assert late.report.degraded is True
    assert str(late.report.fallback_reason).startswith("E_TASK_ILLEGAL_TRANSITION")


async def test_payment_after_a_failed_task_still_decrements_the_fact(seeded):
    """A3: the payment record follows the coins even when the task is already terminal.

    The task cannot be resurrected (FSM), so it stays failed; the fact and the materialized edge
    must still agree with the ownership transfer.
    """
    await _runner(seeded, [_task("kael", "t_seed_debt", "BEGIN_TASK")]).run("kael", 0)
    failed = await _runner(seeded, [_task("kael", "t_seed_debt", "COMPLETE_TASK", "PARTIAL")]).run(
        "kael", 1
    )
    assert failed.report.degraded is False, failed.report.errors
    assert await _task_status(seeded) == "failed"

    paid = await _runner(seeded, [_give("barris", "i_mieszec")]).run("barris", 2)
    assert paid.report.degraded is False, paid.report.errors
    assert await _item_owner(seeded) == "kael"
    assert await _fact_amount(seeded) == 0
    assert await _task_status(seeded) == "failed"


async def test_settlement_trace_replays_with_verified_digests(seeded, tmp_path):
    """A4: a settlement run is deterministic and its trace passes ``replay --verify-checksums``."""
    from socius_engine.cli.commands.replay import replay_trace

    repo = GraphRepository(seeded)
    runner = _runner(
        seeded, [_give("barris", "i_mieszec"), _task("kael", "t_seed_debt", "BEGIN_TASK")]
    )
    trace = TraceWriter(tmp_path / "trace.jsonl")
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=trace,
        session_seed=42,
        agents=["barris", "kael"],
        session_id="d23",
        repository=repo,
        writer=Writer(seeded),
        turn_runner=runner,
    )
    engine.event_queue.ingest(
        ObservationEvent(
            event_id=uuid.uuid4(),
            session_id="d23",
            tick_id=0,
            occurred_at=datetime.now(UTC),
            kind="AGENT_SPEECH",
            source="adapter",
            actor_id="barris",
        )
    )
    try:
        reports = await engine.run(0, 2)
    finally:
        trace.close()

    assert await _fact_amount(seeded) == 0
    assert await _task_status(seeded) == "done"
    replayed = replay_trace(tmp_path / "trace.jsonl", verify=True)
    assert len(replayed) == len(reports) == 2
    assert all(report.recorded_digest for report in replayed)


async def test_give_requires_current_co_location(seeded):
    """T10 re-checks open LOCATED_IN edges in the committed graph, not "ever co-located"."""
    repo = GraphRepository(seeded)
    writer = Writer(seeded)
    snapshot = await repo.ego_subgraph("barris", 0, depth=1, allowed_visibility=["PUBLIC"])
    await writer.commit_turn(
        ValidatedTurn(
            turn_id="d23:move:0",
            session_id="d23",
            tick=0,
            agent_key="barris",
            graph_version=snapshot.graph_version,
            expected_versions={"Agent:barris": snapshot.lock_tokens["Agent:barris"].version},
            actions=(
                ValidatedAction(
                    kind="move",
                    params={
                        "to_key": "rynek",
                        "travel_ticks": 2,
                        "path": ["karczma", "rynek"],
                        "summary": "idę",
                    },
                ),
            ),
        )
    )
    later = await repo.ego_subgraph("barris", 1, depth=1, allowed_visibility=["PUBLIC"])
    with pytest.raises(Conflict):
        await writer.commit_turn(
            ValidatedTurn(
                turn_id="d23:give:1",
                session_id="d23",
                tick=1,
                agent_key="barris",
                graph_version=later.graph_version,
                expected_versions={"Item:i_mieszec": later.lock_tokens["Item:i_mieszec"].version},
                actions=(
                    ValidatedAction(
                        kind="transfer_item",
                        params={"item_key": "i_mieszec", "to_key": "kael", "summary": "płacę"},
                    ),
                ),
            )
        )
    assert await _item_owner(seeded) == "barris"
    assert await _fact_amount(seeded) == 20


async def test_a_missing_task_link_does_not_freeze_the_fact(seeded):
    """A3: the transfer and the fact move together even without a dependency task."""
    async with seeded.session() as session:
        await session.run("MATCH (t:Task {key:'t_seed_debt'})-[r:DEPENDS_ON]->(:Fact) DELETE r")
    result = await _runner(seeded, [_give("barris", "i_mieszec")]).run("barris", 0)
    assert result.report.degraded is False, result.report.errors
    assert await _item_owner(seeded) == "kael"
    assert await _fact_amount(seeded) == 0
    assert await _task_status(seeded) == "open"  # nothing links the debt to a closure


async def test_a_stale_closure_on_a_non_debt_task_is_a_stale_snapshot(seeded):
    """T12 separates the predicate rejection from the CAS failure (no error-class regression).

    Uses ``t_seed_roof`` (neither a debt task nor a D48 delivery task) so both guards return an
    empty result and the stale task version is what surfaces.
    """
    repo = GraphRepository(seeded)
    writer = Writer(seeded)
    snapshot = await repo.ego_subgraph("marta", 0, depth=1, allowed_visibility=["PUBLIC"])
    turn = ValidatedTurn(
        turn_id="d23:stale:roof",
        session_id="d23",
        tick=0,
        agent_key="marta",
        graph_version=snapshot.graph_version,
        expected_versions={"Task:t_seed_roof": 999},
        actions=(
            ValidatedAction(
                kind="update_task",
                params={
                    "task_key": "t_seed_roof",
                    "status": "done",
                    "progress": 1.0,
                    "from_status": "in_progress",
                    "to_status": "done",
                    "requires_settled": True,
                    "summary": "x",
                },
            ),
        ),
    )
    with pytest.raises(Conflict) as excinfo:
        await writer.commit_turn(turn)
    assert excinfo.value.code is ErrorCode.E_STALE_SNAPSHOT


async def test_a_success_closure_of_an_unsettled_debt_is_an_illegal_transition(seeded):
    repo = GraphRepository(seeded)
    writer = Writer(seeded)
    snapshot = await repo.ego_subgraph("kael", 0, depth=1, allowed_visibility=["PUBLIC"])
    turn = ValidatedTurn(
        turn_id="d23:guard:debt",
        session_id="d23",
        tick=0,
        agent_key="kael",
        graph_version=snapshot.graph_version,
        expected_versions={"Task:t_seed_debt": snapshot.lock_tokens["Task:t_seed_debt"].version},
        actions=(
            ValidatedAction(
                kind="update_task",
                params={
                    "task_key": "t_seed_debt",
                    "status": "done",
                    "progress": 1.0,
                    "from_status": "in_progress",
                    "to_status": "done",
                    "requires_settled": True,
                    "summary": "x",
                },
            ),
        ),
    )
    with pytest.raises(Conflict) as excinfo:
        await writer.commit_turn(turn)
    assert excinfo.value.code is ErrorCode.E_TASK_ILLEGAL_TRANSITION


async def test_reseeding_after_a_payment_leaves_one_open_owner(seeded):
    await _runner(seeded, [_give("barris", "i_mieszec")]).run("barris", 0)
    fixture = WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))
    await load_fixture(seeded, fixture)
    open_owners = await _scalar(
        seeded,
        "MATCH (a:Agent)-[r:OWNS]->(i:Item {key:'i_mieszec'}) WHERE r.valid_to_tick IS NULL "
        "RETURN collect(a.key)",
    )
    assert open_owners == ["barris"]
    assert await _fact_amount(seeded) == 20
    assert await _task_status(seeded) == "open"


async def test_the_instrument_agrees_with_the_committed_graph(seeded):
    """A6 parity: replaying the turn's commands reproduces the graph the engine committed."""
    result = await _runner(seeded, [_give("barris", "i_mieszec")]).run("barris", 0)
    assert result.decision is not None and result.command is not None
    report = TickReport(
        session_id="d23",
        tick_id=0,
        status="COMMIT",
        rng_seed=0,
        graph_version_before=0,
        graph_version_after=result.graph_version_after,
        agents=(result.report,),
        commands=(result.command,),
        trace_id="d23:tick:0",
        started_at=datetime.now(UTC),
        finished_at=datetime.now(UTC),
    )
    effects = scenario_effects(
        json.loads(WORLD.read_text(encoding="utf-8")),
        intended_task="t_seed_debt",
        intended_fact="f_seed_debt",
    )
    outcome = outcome_from_reports([report], effects=effects)
    assert outcome["verified_task_closures"] == 1
    assert outcome["final_item_owners"]["i_mieszec"] == await _item_owner(seeded)
    assert outcome["effects"]["debt_amounts"]["f_seed_debt"] == await _fact_amount(seeded)
    assert outcome["final_task_status"]["t_seed_debt"] == await _task_status(seeded)


async def test_seed_keeps_the_debt_link_and_the_coin_consistent(seeded):
    """T1/T2 setup: the fixture's coin covers the debt and the task depends on the fact."""
    fixture = WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))
    coin = next(item for item in fixture.items if item.key == "i_mieszec")
    debt = next(fact for fact in fixture.facts if fact.key == "f_seed_debt")
    assert coin.owner == "barris"
    assert coin.portable is True
    assert coin.value >= int(debt.amount or 0)
    assert ("DEPENDS_ON", "t_seed_debt", "f_seed_debt") in [
        (edge.type, edge.from_key, edge.to) for edge in fixture.edges
    ]
    # The loader materializes the link the settlement predicate reads.
    assert (
        await _scalar(
            seeded,
            "MATCH (t:Task {key:'t_seed_debt'})-[:DEPENDS_ON]->(f:Fact {key:'f_seed_debt'}) "
            "RETURN count(*)",
        )
        == 1
    )
    # No migration is needed for the new edge: the schema is unchanged.
    assert await MigrationRunner(seeded).apply() == []
    assert await load_fixture(seeded, fixture) is not None
