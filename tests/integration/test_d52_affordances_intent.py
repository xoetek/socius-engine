"""D52 integration: INTENT resolution commits typed effects and replay never re-infers."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from benchmarks.harness.metrics import evaluation_from_reports, metrics_from_reports

from socius_engine.domain import ObservationEvent, TickReport, WorldFixture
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

WORLD = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"
SESSION = "d52:it"


def _fixture() -> WorldFixture:
    return WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))


def _payload(agent: str, action: dict[str, Any], *, tick: int = 1) -> str:
    data: dict[str, Any] = {
        "schema_version": "1.0",
        "decision_id": "00000000-0000-4000-8000-000000000001",
        "session_id": SESSION,
        "tick_id": tick,
        "agent_id": agent,
        "context_id": "00000000-0000-4000-8000-000000000002",
        "action": action,
        "rationale": "działanie",
    }
    return json.dumps(data, ensure_ascii=False)


def _intent(agent: str, intent: dict[str, Any], *, tick: int = 1) -> str:
    return _payload(agent, {"type": "INTENT", "intent": intent, "rationale": "chcę"}, tick=tick)


def _runner(driver: Any, responses: list[str]) -> TurnRunner:
    repo = GraphRepository(driver)
    return TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=MockInference(responses),
        gatekeeper=TransactionGatekeeper(repo, Writer(driver)),
        executor=ActionExecutor(),
        context_builder=ContextBuilder(budget_tokens=2000),
        session_id=SESSION,
        intent_synonyms=_fixture().intent_synonyms,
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


async def test_intent_pay_gold_commits_typed_effect_witness_event_and_replay(
    seeded, monkeypatch: pytest.MonkeyPatch
):
    await _move_agent(seeded, "marta", "karczma", 0)
    result = await _runner(
        seeded,
        [_intent("kael", {"verb": "zapłać", "target": "a:barris", "quantity": 3})],
    ).run("kael", 1)
    assert result.report.degraded is False, result.report.errors
    assert result.report.action_type == "PAY_GOLD"
    assert result.report.raw_intent == {
        "verb": "zapłać",
        "target": "a:barris",
        "quantity": 3,
    }
    assert result.report.resolved_action == {
        "type": "PAY_GOLD",
        "rule_id": "zapłać",
        "params": {"target_agent_id": "a:barris", "amount": 3},
    }
    assert result.command is not None and result.command.action.type == "PAY_GOLD"

    assert await _scalar(seeded, "MATCH (a:Agent {key:'kael'}) RETURN a.gold") == 11
    assert await _scalar(seeded, "MATCH (a:Agent {key:'barris'}) RETURN a.gold") == 6
    event_key = f"e_{SESSION}:1:kael:pay:barris:3"
    events = await _rows(
        seeded,
        "MATCH (e:Entity:Event {key: $key}) "
        "OPTIONAL MATCH (e)-[:OCCURRED_AT]->(l:Location) "
        "RETURN properties(e) AS props, collect(DISTINCT l.key) AS locations",
        key=event_key,
    )
    assert len(events) == 1
    assert events[0]["props"]["kind"] == "trade"
    assert events[0]["props"]["visibility"] == "PUBLIC"
    assert events[0]["props"]["actor_key"] == "kael"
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
    assert roles == {"kael": "actor", "barris": "target", "marta": "witness"}

    tick = TickReport(
        session_id=SESSION,
        tick_id=1,
        status="COMMIT",
        rng_seed=42,
        graph_version_before=0,
        graph_version_after=1,
        agents=(result.report,),
        commands=(result.command,),
        trace_id="t",
        started_at=datetime.now(UTC),
        finished_at=datetime.now(UTC),
    )
    metrics = metrics_from_reports([tick])
    evaluation = evaluation_from_reports([tick])
    assert metrics["intent_commits"] == 1
    assert metrics["intent_resolved_by_action"] == {"PAY_GOLD": 1}
    assert metrics["intent_resolved_by_rule"] == {"zapłać": 1}
    assert metrics["intent_unsupported"] == {"repairable": 0, "recovered": 0, "degraded": 0}
    assert evaluation["intent_commits"] == 1

    # Replay commits the recorded typed decision without calling the resolver.
    import socius_engine.domain.intent as intent_module

    def _boom(*_args: Any, **_kwargs: Any) -> Any:
        raise AssertionError("resolver must not be called on replay")

    monkeypatch.setattr(intent_module, "resolve_intent", _boom)
    replayed = await _runner(seeded, []).run_recorded("kael", 1, decision=result.decision)
    assert replayed.report.degraded is False
    assert replayed.report.action_type == "PAY_GOLD"
    assert replayed.command is None  # writer ledger replay: not dispatched twice
    assert await _scalar(seeded, "MATCH (a:Agent {key:'kael'}) RETURN a.gold") == 11
    assert await _scalar(seeded, "MATCH (a:Agent {key:'barris'}) RETURN a.gold") == 6
    assert (
        await _scalar(
            seeded,
            "MATCH (e:Event {key: $key}) RETURN count(e)",
            key=event_key,
        )
        == 1
    )


async def test_intent_begin_drop_and_complete_task_with_condition(seeded):
    begun = await _runner(
        seeded,
        [_intent("marta", {"verb": "zacznij", "target": "t_seed_herbs"}, tick=1)],
    ).run("marta", 1)
    assert begun.report.degraded is False, begun.report.errors
    assert begun.report.action_type == "BEGIN_TASK"
    assert begun.report.resolved_action["rule_id"] == "zacznij"
    assert begun.decision is not None and begun.decision.task_ref is not None
    assert await _scalar(seeded, "MATCH (t:Task {key:'t_seed_herbs'}) RETURN t.status") == (
        "in_progress"
    )

    dropped = await _runner(
        seeded,
        [_intent("marta", {"verb": "upuść", "object": "i:i_ziola"}, tick=2)],
    ).run("marta", 2)
    assert dropped.report.degraded is False, dropped.report.errors
    assert dropped.report.action_type == "INTERACT_WITH"
    assert dropped.report.resolved_action["rule_id"] == "upuść"
    assert await _scalar(seeded, "MATCH (i:Item {key:'i_ziola'}) RETURN i.owner_key") is None

    closed = await _runner(
        seeded,
        [_intent("marta", {"verb": "zakończ", "target": "t_seed_herbs"}, tick=3)],
    ).run("marta", 3)
    assert closed.report.degraded is False, closed.report.errors
    assert closed.report.action_type == "COMPLETE_TASK"
    assert closed.report.resolved_action == {
        "type": "COMPLETE_TASK",
        "rule_id": "zakończ",
        "params": {
            "task_id": "t_seed_herbs",
            "outcome": "SUCCESS",
            "evidence": None,
            "status": "COMPLETED",
        },
    }
    assert await _scalar(seeded, "MATCH (t:Task {key:'t_seed_herbs'}) RETURN t.status") == "done"


async def test_unmapped_intent_degrades_without_write(seeded):
    repo = GraphRepository(seeded)
    before = await repo.world_state()
    counts_before = {
        label: await _scalar(seeded, f"MATCH (n:{label}) RETURN count(n)")
        for label in ("Event", "Item", "Task", "Fact")
    }
    gold_before = await _scalar(seeded, "MATCH (a:Agent {key:'kael'}) RETURN a.gold")
    result = await _runner(
        seeded,
        [
            _intent("kael", {"verb": "sprzedaj", "object": "i:i_noz"}, tick=1),
            _intent("kael", {"verb": "sprzedaj", "object": "i:i_noz"}, tick=1),
            _intent("kael", {"verb": "sprzedaj", "object": "i:i_noz"}, tick=1),
        ],
    ).run("kael", 1)
    assert result.report.degraded is True
    assert result.report.action_type == "WAIT"
    assert result.report.attempted_action_type == "INTENT"
    assert str(result.report.fallback_reason).startswith("E_INTENT_UNSUPPORTED")
    assert result.report.rejected_attempts
    assert all(
        a.error_code == "E_INTENT_UNSUPPORTED" and "/action/intent" in a.error_detail
        for a in result.report.rejected_attempts
    )
    assert result.report.raw_intent == {"verb": "sprzedaj", "object": "i:i_noz"}
    assert result.report.resolved_action is None
    assert result.command is None
    after = await repo.world_state()
    assert after["graph_version"] == before["graph_version"]
    assert await _scalar(seeded, "MATCH (a:Agent {key:'kael'}) RETURN a.gold") == gold_before
    counts_after = {
        label: await _scalar(seeded, f"MATCH (n:{label}) RETURN count(n)")
        for label in ("Event", "Item", "Task", "Fact")
    }
    assert counts_after == counts_before


async def test_affordances_render_from_the_committed_graph_snapshot(seeded):
    repo = GraphRepository(seeded)
    kael_ctx = await repo.ego_subgraph("kael", 0, depth=2, allowed_visibility=["PUBLIC"])
    kael_built = ContextBuilder(budget_tokens=2000).build(
        kael_ctx, agent_key="kael", tasks=await repo.open_tasks("kael")
    )
    kael_offers = kael_built.sections["DOSTĘPNE"]
    assert "AGENT a:barris (nieznajomy)|SPEAK_TO,PAY_GOLD" in kael_offers
    assert "ZADANIE t_seed_debt|BEGIN_TASK" in kael_offers
    # barris-owned items hidden from kael's snapshot are not offered.
    assert not any(line.startswith("PRZEDMIOT") for line in kael_offers)

    marta_ctx = await repo.ego_subgraph("marta", 0, depth=2, allowed_visibility=["PUBLIC"])
    marta_built = ContextBuilder(budget_tokens=2000).build(
        marta_ctx, agent_key="marta", tasks=await repo.open_tasks("marta")
    )
    assert marta_built.sections["DOSTĘPNE"] == (
        "PRZEDMIOT i:i_list|list gończy|DROP,USE",
        "PRZEDMIOT i:i_ziola|zioła|DROP,USE",
        "ZADANIE t_seed_herbs|BEGIN_TASK",
    )
    assert "INTENT" in marta_built.text
    assert "MOVE_TO" in marta_built.text  # the legend points to MIEJSCE exits


async def test_engine_tick_commits_a_typed_intent_action(seeded, tmp_path: Path):
    """A minimal engine tick commits a typed intent action with a real graph."""
    repo = GraphRepository(seeded)
    runner = _runner(
        seeded,
        [_intent("kael", {"verb": "zapłać", "target": "a:barris", "quantity": 1}, tick=0)],
    )
    queue = EventQueue()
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
    trace = TraceWriter(tmp_path / "trace.jsonl")
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=queue,
        trace=trace,
        session_seed=42,
        agents=["kael"],
        session_id=SESSION,
        repository=repo,
        writer=Writer(seeded),
        turn_runner=runner,
        ambient_beats=[],
        enable_planner=False,
    )
    try:
        report = await engine.run_tick(0)
    finally:
        trace.close()
    assert report.status == "COMMIT"
    assert report.agents and report.agents[0].action_type == "PAY_GOLD"
    assert report.agents[0].degraded is False
    assert await _scalar(seeded, "MATCH (a:Agent {key:'kael'}) RETURN a.gold") == 13
