"""D51 integration: improvised action Event, witness stimulus and declarative conditions."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest

from socius_engine.domain import (
    ActivationPlan,
    Conflict,
    ErrorCode,
    ObservationEvent,
    ValidatedAction,
    ValidatedTurn,
)
from socius_engine.graph import GraphRAGRetriever, GraphRepository
from socius_engine.graph.queries import read_query
from socius_engine.graph.writer import Writer
from socius_engine.inference import InferenceOutcome, MockInference
from socius_engine.orchestrator import (
    ActionExecutor,
    ActivationScheduler,
    ContextBuilder,
    EventQueue,
    TickEngine,
    TransactionGatekeeper,
    TurnRunner,
)
from socius_engine.orchestrator.activation import AgentSignals
from socius_engine.simulation import NullAdapter
from socius_engine.telemetry import TraceWriter

SESSION = "d51:it"
AGENTS = ["kael", "barris", "marta"]
WHAT = "tańczy w środku bójki"


def _payload(agent: str, action: dict[str, Any], *, task: str | None = None) -> str:
    data: dict[str, Any] = {
        "schema_version": "1.0",
        "decision_id": "00000000-0000-4000-8000-000000000001",
        "session_id": SESSION,
        "tick_id": 1,
        "agent_id": agent,
        "context_id": "00000000-0000-4000-8000-000000000002",
        "action": action,
        "rationale": "działanie",
    }
    if task is not None:
        data["task_ref"] = {"task_id": task, "title": "zadanie", "status": "in_progress"}
    return json.dumps(data, ensure_ascii=False)


def _improv(agent: str = "kael", what: str = WHAT) -> str:
    return _payload(agent, {"type": "IMPROVISE", "what": what, "rationale": "robię swoje"})


def _complete(agent: str, task: str, outcome: str = "SUCCESS") -> str:
    return _payload(
        agent,
        {"type": "COMPLETE_TASK", "task_id": task, "outcome": outcome, "rationale": "kończę"},
        task=task,
    )


def _begin(agent: str, task: str) -> str:
    return _payload(
        agent, {"type": "BEGIN_TASK", "task_id": task, "rationale": "zaczynam"}, task=task
    )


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


async def _rows(driver: Any, query: str, **params: Any) -> list[dict[str, Any]]:
    async with driver.session() as session:
        result = await session.run(query, **params)
        return [dict(record) async for record in result]


async def _scalar(driver: Any, query: str, **params: Any) -> Any:
    async with driver.session() as session:
        record = await (await session.run(query, **params)).single()
    assert record is not None, query
    return record[0]


async def _move_agent(driver: Any, agent: str, location: str, tick: int) -> None:
    async with driver.session() as session:
        await session.run(
            "MATCH (:Agent {key: $agent})-[r:LOCATED_IN]->() "
            "WHERE r.valid_to_tick IS NULL SET r.valid_to_tick = $tick",
            agent=agent,
            tick=tick,
        )
        await session.run(
            "MATCH (a:Agent {key: $agent}), (l:Location {key: $location}) "
            "CREATE (a)-[r:LOCATED_IN {valid_from_tick: $tick, since_tick: $tick, "
            "valid_to_tick: null, source: 'world_init', confidence: 1.0, version: 1}]->(l)",
            agent=agent,
            location=location,
            tick=tick,
        )


async def _create_dorian(driver: Any) -> None:
    async with driver.session() as session:
        await session.run(
            """
            CREATE (d:Entity:Agent {
                key: 'dorian', id: 'd51_dorian', label: 'Agent', name: 'Dorian',
                kind: 'npc', role: 'gosc', mood: 0.1, energy: 0.8, gold: 2,
                traits: [], status: 'alive', cognitive_state: 'ACTIVE',
                last_think_tick: 0, next_think_tick: 0, source: 'world_init',
                confidence: 1.0, visibility: 'PUBLIC', schema_version: 1,
                created_tick: 0, updated_tick: 0, version: 1
            })
            WITH d
            MATCH (l:Entity:Location {key: 'rynek'})
            CREATE (d)-[:LOCATED_IN {
                valid_from_tick: 0, since_tick: 0, valid_to_tick: null,
                source: 'world_init', confidence: 1.0, version: 1
            }]->(l)
            """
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


# -- A1/A2/A3: improvised event, visibility and stimulus -----------------------


async def test_improvise_writes_only_action_event_with_witnesses_and_visibility(seeded):
    await _move_agent(seeded, "marta", "karczma", 0)
    await _create_dorian(seeded)
    counts_before = {
        label: await _scalar(seeded, f"MATCH (n:{label}) RETURN count(n)")
        for label in ("Fact", "Item", "Task", "Event")
    }
    result = await _runner(seeded, [_improv()]).run("kael", 1)
    assert result.report.degraded is False, result.report.errors
    assert result.report.action_type == "IMPROVISE"
    assert result.command is not None
    assert result.command.action.type == "IMPROVISE"
    event_key = "e_d51:it:1:kael:improv"
    events = await _rows(
        seeded,
        "MATCH (e:Entity:Event {key: $key}) "
        "OPTIONAL MATCH (e)-[:OCCURRED_AT]->(l:Location) "
        "RETURN properties(e) AS props, collect(DISTINCT l.key) AS locations",
        key=event_key,
    )
    assert len(events) == 1
    props = events[0]["props"]
    assert props["kind"] == "action"
    assert props["visibility"] == "PUBLIC"
    assert props["summary"] == f"Kael: {WHAT}"
    assert props["actor_key"] == "kael"
    assert props["location_key"] == "karczma"
    assert events[0]["locations"] == ["karczma"]
    roles = {
        str(row["agent"]): str(row["role"])
        for row in await _rows(
            seeded,
            "MATCH (a:Agent)-[r:PARTICIPATED_IN]->(:Event {key: $key}) "
            "RETURN a.key AS agent, r.role AS role",
            key=event_key,
        )
    }
    assert roles == {"kael": "actor", "barris": "witness", "marta": "witness"}
    # No Fact / Item / Task was written; only the one action Event.
    counts_after = {
        label: await _scalar(seeded, f"MATCH (n:{label}) RETURN count(n)")
        for label in ("Fact", "Item", "Task", "Event")
    }
    assert counts_after == {
        "Fact": counts_before["Fact"],
        "Item": counts_before["Item"],
        "Task": counts_before["Task"],
        "Event": counts_before["Event"] + 1,
    }
    assert (
        await _scalar(
            seeded,
            "MATCH (:Agent)-[r:PARTICIPATED_IN]->(:Event {key: $key}) RETURN count(r)",
            key=event_key,
        )
        == 3
    )

    repo = GraphRepository(seeded)
    for witness in ("barris", "marta"):
        ctx = await repo.ego_subgraph(witness, 2, depth=2, allowed_visibility=["PUBLIC"])
        built = ContextBuilder(budget_tokens=2000).build(ctx, agent_key=witness)
        assert event_key in {node.key for node in ctx.nodes}
        assert any(
            line.startswith("ZDARZ t=1") and f"Kael: {WHAT}" in line
            for line in built.sections["ZDARZENIA"]
        )
    dorian_ctx = await repo.ego_subgraph("dorian", 2, depth=2, allowed_visibility=["PUBLIC"])
    dorian_built = ContextBuilder(budget_tokens=2000).build(dorian_ctx, agent_key="dorian")
    assert event_key not in {node.key for node in dorian_ctx.nodes}
    assert WHAT not in dorian_built.text

    # Replaying the same turn is a ledger no-op: still exactly one Event.
    replayed = await _runner(seeded, [_improv()]).run("kael", 1)
    assert replayed.report.degraded is False
    assert (
        await _scalar(
            seeded,
            "MATCH (e:Event {key: $key}) RETURN count(e)",
            key=event_key,
        )
        == 1
    )


class _RecordingScheduler(ActivationScheduler):
    def __init__(self) -> None:
        super().__init__()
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
        plan = super().activate(agents, states, events, tick, signals=signals)
        self.plans.append(plan)
        self.seen_events.append(tuple(events))
        return plan


class _ImprovPromptInference:
    def __init__(self) -> None:
        self.prompts: dict[tuple[int, str], str] = {}

    async def generate(self, messages: Any, **kwargs: Any) -> InferenceOutcome:
        text = str(messages[-1]["content"])
        tick = int(text.split("t=", 1)[1].split(" ", 1)[0]) if "t=" in text else 0
        agent = ""
        for line in text.splitlines():
            if line.startswith("AGENT a:"):
                agent = line.split("a:", 1)[1].split(" ", 1)[0].split("|", 1)[0]
                break
        self.prompts[(tick, agent)] = text
        if tick == 0 and agent == "kael":
            content = _improv("kael")
        else:
            content = _payload(
                agent or "kael", {"type": "WAIT", "duration_ticks": 1, "rationale": "czekam"}
            )
            content = json.loads(content)
            content["tick_id"] = tick
            content = json.dumps(content, ensure_ascii=False)
        return InferenceOutcome(content=content, attempts=1)


def _stim_engine(
    driver: Any,
    tmp_path: Path,
    *,
    inference: _ImprovPromptInference,
    scheduler: ActivationScheduler,
    name: str = "trace.jsonl",
) -> TickEngine:
    repo = GraphRepository(driver)
    runner = TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=inference,
        gatekeeper=TransactionGatekeeper(repo, Writer(driver)),
        executor=ActionExecutor(),
        context_builder=ContextBuilder(budget_tokens=2000),
        session_id=SESSION,
    )
    queue = EventQueue()
    # A tick-0 stimulus makes kael ACTIVE deterministically (no ambient wake dependency).
    queue.ingest(
        ObservationEvent(
            event_id=uuid4(),
            session_id=SESSION,
            tick_id=0,
            occurred_at=datetime.now(UTC),
            kind="AGENT_SPEECH",
            source="adapter",
            actor_id="kael",
        )
    )
    return TickEngine(
        adapter=NullAdapter(),
        event_queue=queue,
        trace=TraceWriter(tmp_path / name),
        session_seed=42,
        agents=list(AGENTS),
        session_id=SESSION,
        scheduler=scheduler,
        repository=repo,
        writer=Writer(driver),
        turn_runner=runner,
        ambient_beats=[],
        enable_planner=False,
    )


async def test_committed_improvise_stimulates_co_located_witnesses_next_tick(seeded, tmp_path):
    await _move_agent(seeded, "marta", "karczma", 0)
    await _create_dorian(seeded)
    inference = _ImprovPromptInference()
    scheduler = _RecordingScheduler()
    engine = _stim_engine(seeded, tmp_path, inference=inference, scheduler=scheduler)
    try:
        reports = await engine.run(0, 2)
    finally:
        engine.trace.close()

    assert [r.status for r in reports] == ["COMMIT", "COMMIT"]
    assert engine.stimulus_errors == []
    assert all(not a.degraded for r in reports for a in r.agents)
    assert len(scheduler.seen_events[1]) == 1
    stimulus = scheduler.seen_events[1][0]
    assert stimulus.actor_id == "kael"
    assert stimulus.kind == "OBJECT_INTERACTION"
    assert stimulus.target_ids == ("barris", "marta")
    assert stimulus.payload == {"summary": f"kael: {WHAT}"}
    reasons = scheduler.plans[1].reasons
    assert "event" in reasons["barris"]
    assert "event" in reasons["marta"]
    assert "event" not in reasons.get("dorian", "")
    assert "dorian" not in scheduler.plans[1].active
    for witness in ("barris", "marta"):
        prompt = inference.prompts[(1, witness)]
        assert f"kael: {WHAT}" in prompt


async def test_replaying_improvise_tick_enqueues_one_stimulus(seeded, tmp_path):
    await _move_agent(seeded, "marta", "karczma", 0)
    inference = _ImprovPromptInference()
    scheduler = _RecordingScheduler()
    engine = _stim_engine(seeded, tmp_path, inference=inference, scheduler=scheduler)
    try:
        first = await engine.run_tick(0)
        depth_after_first = engine.event_queue.depth
        second = await engine.run_tick(0)
    finally:
        engine.trace.close()
    assert first.status == "COMMIT" and second.status == "COMMIT"
    assert depth_after_first == 1
    assert engine.event_queue.depth == 1
    events = await engine.event_queue.freeze(1)
    assert len(events) == 1
    assert events[0].target_ids == ("barris", "marta")


# -- A4/A5: declarative conditions, precheck and commit backstop ----------------


def _update_task_turn(
    task: str,
    task_version: int,
    graph_version: int,
    *,
    tick: int = 5,
    agent: str = "marta",
) -> ValidatedTurn:
    return ValidatedTurn(
        turn_id=f"d51:guard:{task}:{tick}",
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


async def test_legacy_deliver_item_precheck_commit_backstop_and_t21_equivalence(seeded):
    begun = await _runner(seeded, [_begin("marta", "t_seed_herbs")]).run("marta", 1)
    assert begun.report.degraded is False, begun.report.errors

    # Snapshot precheck: repairable rejection, no commit, detail has the pointer not a guard.
    wrong = await _runner(seeded, [_complete("marta", "t_seed_herbs")] * 3).run("marta", 2)
    assert wrong.report.degraded is True
    assert str(wrong.report.fallback_reason).startswith(ErrorCode.E_TASK_REQUIREMENT_UNMET.value)
    assert wrong.report.rejected_attempts
    assert all(
        a.error_code == ErrorCode.E_TASK_REQUIREMENT_UNMET.value
        and "/action/task_id" in a.error_detail
        and "guard=" not in a.error_detail
        for a in wrong.report.rejected_attempts
    )
    assert (
        await _scalar(seeded, "MATCH (t:Task {key:'t_seed_herbs'}) RETURN t.status")
        == "in_progress"
    )

    # T21 and T23 are semantically equivalent for the legacy item_at condition (unmet row).
    async with seeded.session() as session:
        t21_unmet = await (
            await session.run(read_query("T21_delivery_guard"), task_key="t_seed_herbs")
        ).single()
        t23_unmet = await (
            await session.run(read_query("T23_condition_item_at"), task_key="t_seed_herbs", tick=2)
        ).single()
    assert t21_unmet is not None and t23_unmet is not None

    # Commit-time backstop (direct writer, bypassing the snapshot precheck) refuses the race.
    repo = GraphRepository(seeded)
    gv = int((await repo.world_state())["graph_version"])
    tv = int(await _scalar(seeded, "MATCH (t:Task {key:'t_seed_herbs'}) RETURN t.version"))
    with pytest.raises(Conflict) as exc:
        await Writer(seeded).commit_turn(_update_task_turn("t_seed_herbs", tv, gv))
    assert exc.value.code is ErrorCode.E_TASK_REQUIREMENT_UNMET
    assert exc.value.guard == "condition_item_at"

    # Deliver the herbs to rynek: both guards clear and SUCCESS closes the task.
    dropped = await _runner(
        seeded,
        [
            _payload(
                "marta",
                {
                    "type": "INTERACT_WITH",
                    "target_object_id": "i:i_ziola",
                    "verb": "DROP",
                    "rationale": "kładę",
                },
            )
        ],
    ).run("marta", 3)
    assert dropped.report.degraded is False, dropped.report.errors
    async with seeded.session() as session:
        t21_met = await (
            await session.run(read_query("T21_delivery_guard"), task_key="t_seed_herbs")
        ).single()
        t23_met = await (
            await session.run(read_query("T23_condition_item_at"), task_key="t_seed_herbs", tick=3)
        ).single()
    assert t21_met is None and t23_met is None
    # The rendered task line now reports the condition as met.
    tasks = await repo.open_tasks("marta")
    built = ContextBuilder(budget_tokens=2000).build(
        await repo.ego_subgraph("marta", 4, depth=2, allowed_visibility=["PUBLIC"]),
        agent_key="marta",
        tasks=tasks,
    )
    assert "warunek: item_at(i_ziola, rynek) — SPEŁNIONY" in built.text

    closed = await _runner(seeded, [_complete("marta", "t_seed_herbs")]).run("marta", 4)
    assert closed.report.degraded is False, closed.report.errors
    assert await _scalar(seeded, "MATCH (t:Task {key:'t_seed_herbs'}) RETURN t.status") == "done"


async def test_at_condition_precheck_and_commit_guard(seeded):
    # marta starts at rynek: at(marta, rynek) is met, at(marta, karczma) is unmet.
    await _set_task_condition(
        seeded,
        "t_seed_herbs",
        kind="at",
        agent="marta",
        location="karczma",
    )
    begun = await _runner(seeded, [_begin("marta", "t_seed_herbs")]).run("marta", 1)
    assert begun.report.degraded is False, begun.report.errors
    unmet = await _runner(seeded, [_complete("marta", "t_seed_herbs")] * 3).run("marta", 2)
    assert unmet.report.degraded is True
    assert str(unmet.report.fallback_reason).startswith(ErrorCode.E_TASK_REQUIREMENT_UNMET.value)
    assert all(
        a.error_code == ErrorCode.E_TASK_REQUIREMENT_UNMET.value
        and "/action/task_id" in a.error_detail
        and "guard=" not in a.error_detail
        for a in unmet.report.rejected_attempts
    )

    repo = GraphRepository(seeded)
    gv = int((await repo.world_state())["graph_version"])
    tv = int(await _scalar(seeded, "MATCH (t:Task {key:'t_seed_herbs'}) RETURN t.version"))
    with pytest.raises(Conflict) as exc:
        await Writer(seeded).commit_turn(_update_task_turn("t_seed_herbs", tv, gv))
    assert exc.value.code is ErrorCode.E_TASK_REQUIREMENT_UNMET
    assert exc.value.guard == "condition_at"

    await _set_task_condition(seeded, "t_seed_herbs", kind="at", agent="marta", location="rynek")
    closed = await _runner(seeded, [_complete("marta", "t_seed_herbs")]).run("marta", 3)
    assert closed.report.degraded is False, closed.report.errors
    assert await _scalar(seeded, "MATCH (t:Task {key:'t_seed_herbs'}) RETURN t.status") == "done"


async def test_item_owned_condition_precheck_and_commit_guard(seeded):
    # i_ziola is owned by (and visible to) marta; item_owned(i_ziola, kael) is snapshot-derivable false.
    await _set_task_condition(
        seeded, "t_seed_herbs", kind="item_owned", item="i_ziola", agent="kael"
    )
    begun = await _runner(seeded, [_begin("marta", "t_seed_herbs")]).run("marta", 1)
    assert begun.report.degraded is False, begun.report.errors
    unmet = await _runner(seeded, [_complete("marta", "t_seed_herbs")] * 3).run("marta", 2)
    assert unmet.report.degraded is True
    assert str(unmet.report.fallback_reason).startswith(ErrorCode.E_TASK_REQUIREMENT_UNMET.value)
    assert all(
        a.error_code == ErrorCode.E_TASK_REQUIREMENT_UNMET.value
        and "/action/task_id" in a.error_detail
        and "guard=" not in a.error_detail
        for a in unmet.report.rejected_attempts
    )

    repo = GraphRepository(seeded)
    gv = int((await repo.world_state())["graph_version"])
    tv = int(await _scalar(seeded, "MATCH (t:Task {key:'t_seed_herbs'}) RETURN t.version"))
    with pytest.raises(Conflict) as exc:
        await Writer(seeded).commit_turn(_update_task_turn("t_seed_herbs", tv, gv))
    assert exc.value.code is ErrorCode.E_TASK_REQUIREMENT_UNMET
    assert exc.value.guard == "condition_item_owned"

    # marta owns i_ziola: the condition is met and SUCCESS closes the task.
    await _set_task_condition(
        seeded, "t_seed_herbs", kind="item_owned", item="i_ziola", agent="marta"
    )
    closed = await _runner(seeded, [_complete("marta", "t_seed_herbs")]).run("marta", 3)
    assert closed.report.degraded is False, closed.report.errors
    assert await _scalar(seeded, "MATCH (t:Task {key:'t_seed_herbs'}) RETURN t.status") == "done"


async def test_debt_amount_condition_precheck_and_commit_guard(seeded):
    # f_seed_work_marta is known to marta (in its snapshot); actual amount coalesces to 0.
    await _set_task_condition(
        seeded, "t_seed_herbs", kind="debt_amount", fact="f_seed_work_marta", amount=5
    )
    begun = await _runner(seeded, [_begin("marta", "t_seed_herbs")]).run("marta", 1)
    assert begun.report.degraded is False, begun.report.errors
    unmet = await _runner(seeded, [_complete("marta", "t_seed_herbs")] * 3).run("marta", 2)
    assert unmet.report.degraded is True
    assert str(unmet.report.fallback_reason).startswith(ErrorCode.E_TASK_REQUIREMENT_UNMET.value)
    assert all(
        a.error_code == ErrorCode.E_TASK_REQUIREMENT_UNMET.value
        and "/action/task_id" in a.error_detail
        and "guard=" not in a.error_detail
        for a in unmet.report.rejected_attempts
    )

    repo = GraphRepository(seeded)
    gv = int((await repo.world_state())["graph_version"])
    tv = int(await _scalar(seeded, "MATCH (t:Task {key:'t_seed_herbs'}) RETURN t.version"))
    with pytest.raises(Conflict) as exc:
        await Writer(seeded).commit_turn(_update_task_turn("t_seed_herbs", tv, gv))
    assert exc.value.code is ErrorCode.E_TASK_REQUIREMENT_UNMET
    assert exc.value.guard == "condition_debt_amount"

    async with seeded.session() as session:
        await session.run("MATCH (f:Fact {key:'f_seed_work_marta'}) SET f.amount = 5")
    closed = await _runner(seeded, [_complete("marta", "t_seed_herbs")]).run("marta", 3)
    assert closed.report.degraded is False, closed.report.errors
    assert await _scalar(seeded, "MATCH (t:Task {key:'t_seed_herbs'}) RETURN t.status") == "done"
