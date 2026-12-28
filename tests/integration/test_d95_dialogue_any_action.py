"""D95 integration (real Neo4j): dialogue-on-action commits action + appended public speech.

Drives the product ``TurnRunner`` -> ``TransactionGatekeeper`` -> ``Writer`` path on the seeded
demo world and reads the committed graph: PAY_GOLD + dialogue (listener + co-located witness +
OCCURRED_AT, no extra relation_note), WAIT + dialogue (broadcast witnesses, trust-neutral),
MOVE_TO + dialogue (move Event + broadcast speech Event carrying the departure origin and its
co-located witnesses at the departure tick), replay idempotency of a dialogue-carrying turn, and
the next-tick ``AGENT_SPEECH`` stimulus for the MOVE_TO witnesses.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest

from socius_engine.domain import ActivationPlan, ObservationEvent
from socius_engine.graph import GraphRAGRetriever, GraphRepository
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

SESSION = "d95:test"
AGENTS = ["kael", "barris", "marta"]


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


def _raw(action: dict[str, object], *, dialogue: str, tick: int = 1) -> str:
    payload: dict[str, object] = {
        "schema_version": "1.0",
        "decision_id": "00000000-0000-4000-8000-000000000001",
        "session_id": SESSION,
        "tick_id": tick,
        "agent_id": "kael",
        "context_id": "00000000-0000-4000-8000-000000000002",
        "action": action,
        "dialogue": dialogue,
        "rationale": "działanie z wypowiedzią",
    }
    return json.dumps(payload, ensure_ascii=False)


def _runner(driver: Any, responses: list[str]) -> TurnRunner:
    repo = GraphRepository(driver)
    return TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=MockInference(responses),
        gatekeeper=TransactionGatekeeper(repo, Writer(driver)),
        executor=ActionExecutor(),
        context_builder=ContextBuilder(budget_tokens=2000),
        session_id=SESSION,
        max_attempts=3,
    )


async def _participants(driver: Any, event_key: str) -> dict[str, str]:
    rows = await _rows(
        driver,
        "MATCH (p)-[r:PARTICIPATED_IN]->(e:Event {key: $key}) "
        "RETURN p.key AS key, r.role AS role ORDER BY p.key",
        key=event_key,
    )
    return {str(row["key"]): str(row["role"]) for row in rows}


async def test_pay_gold_with_dialogue_commits_payment_and_listener_witness_dialogue_event(
    seeded: Any,
) -> None:
    await _move_agent(seeded, "marta", "karczma", 0)
    raw = _raw(
        {
            "type": "PAY_GOLD",
            "target_agent_id": "a:barris",
            "amount": 2,
            "rationale": "płacę",
        },
        dialogue="Masz, oddaj wieczorem.",
        tick=1,
    )
    result = await _runner(seeded, [raw]).run("kael", 1)
    assert result.report.degraded is False
    assert result.report.attempts == 1
    assert result.report.rejected_attempts == ()
    event_key = f"e_{SESSION}:1:kael:speak:2"
    assert result.report.appended_speech == {event_key: "Masz, oddaj wieczorem."}

    # Payment moved gold in the same commit.
    assert await _scalar(seeded, "MATCH (a:Agent {key:'kael'}) RETURN a.gold") == 12
    assert await _scalar(seeded, "MATCH (a:Agent {key:'barris'}) RETURN a.gold") == 5
    assert (
        await _scalar(
            seeded,
            "MATCH (:Agent {key:'kael'})-[r:KNOWS]->(:Agent {key:'barris'}) RETURN r.last_reason",
        )
        == "pay_gold"
    )

    # Appended public dialogue Event: actor + listener + co-located witness + OCCURRED_AT.
    event = await _rows(
        seeded,
        "MATCH (e:Event {key: $key})-[o:OCCURRED_AT]->(l:Location) "
        "RETURN e.kind AS kind, e.visibility AS visibility, e.tick AS tick, "
        "e.actor_key AS actor_key, e.summary AS summary, l.key AS location",
        key=event_key,
    )
    assert event == [
        {
            "kind": "dialogue",
            "visibility": "PUBLIC",
            "tick": 1,
            "actor_key": "kael",
            "summary": "Masz, oddaj wieczorem.",
            "location": "karczma",
        }
    ]
    assert await _participants(seeded, event_key) == {
        "barris": "listener",
        "kael": "actor",
        "marta": "witness",
    }
    # The spoken line adds no trust of its own: the payment's single note is the only delta.
    knows = await _rows(
        seeded,
        "MATCH (:Agent {key:'kael'})-[r:KNOWS]->(:Agent {key:'barris'}) "
        "RETURN r.trust AS trust, r.affinity AS affinity, r.version AS version",
    )
    assert len(knows) == 1
    assert knows[0]["trust"] == pytest.approx(0.4)
    assert knows[0]["affinity"] == pytest.approx(0.45)
    # No CALLS claim and no extra KNOWS edge to the witness.
    assert await _scalar(seeded, "MATCH ()-[r:CALLS]->() RETURN count(r)") == 0
    assert (
        await _scalar(
            seeded, "MATCH (:Agent {key:'kael'})-[:KNOWS]->(:Agent {key:'marta'}) RETURN count(*)"
        )
        == 0
    )


async def test_wait_with_dialogue_broadcasts_to_colocated_witnesses_trust_free(seeded: Any) -> None:
    await _move_agent(seeded, "marta", "karczma", 0)
    raw = _raw(
        {"type": "WAIT", "duration_ticks": 1, "rationale": "czekam"},
        dialogue="Czekam tu na wieści.",
        tick=2,
    )
    result = await _runner(seeded, [raw]).run("kael", 2)
    assert result.report.degraded is False
    event_key = f"e_{SESSION}:2:kael:speak:1"
    assert result.report.appended_speech == {event_key: "Czekam tu na wieści."}
    assert await _participants(seeded, event_key) == {
        "barris": "witness",
        "kael": "actor",
        "marta": "witness",
    }
    assert (
        await _scalar(
            seeded,
            "MATCH (e:Event {key: $key})-[:OCCURRED_AT]->(l:Location) RETURN l.key",
            key=event_key,
        )
        == "karczma"
    )
    # WAIT + dialogue is trust-neutral: no KNOWS edge is created or moved.
    assert await _scalar(
        seeded,
        "MATCH (:Agent {key:'kael'})-[r:KNOWS]->(:Agent {key:'barris'}) RETURN r.trust",
    ) == pytest.approx(0.3)
    assert (
        await _scalar(
            seeded, "MATCH (:Agent {key:'kael'})-[:KNOWS]->(:Agent {key:'marta'}) RETURN count(*)"
        )
        == 0
    )


async def test_move_to_with_dialogue_commits_move_event_and_broadcast_speech_event(
    seeded: Any,
) -> None:
    await _move_agent(seeded, "marta", "karczma", 0)
    raw = _raw(
        {
            "type": "MOVE_TO",
            "target_location_id": "l:rynek",
            "rationale": "idę",
        },
        dialogue="Wychodzę na rynek.",
        tick=3,
    )
    result = await _runner(seeded, [raw]).run("kael", 3)
    assert result.report.degraded is False
    # D95-D2.2/D2.3: the appended speak is emitted before T18_move closes the origin stay, so
    # it is commit action 0 and its deterministic key is e_<turn>:speak:0.
    event_key = f"e_{SESSION}:3:kael:speak:0"
    assert result.report.appended_speech == {event_key: "Wychodzę na rynek."}
    # The move state and its departure Event are committed atomically with the speech Event.
    agent = await _rows(
        seeded,
        "MATCH (a:Agent {key:'kael'}) RETURN a.moving_to AS moving_to, "
        "a.moving_from AS moving_from, a.arrival_tick AS arrival_tick",
    )
    assert agent == [{"moving_to": "rynek", "moving_from": "karczma", "arrival_tick": 5}]
    kinds = await _rows(
        seeded,
        "MATCH (e:Event {actor_key:'kael'}) WHERE e.tick = 3 "
        "RETURN e.key AS key, e.kind AS kind ORDER BY e.key",
    )
    assert kinds == [
        {"key": f"e_{SESSION}:3:kael:move", "kind": "movement"},
        {"key": event_key, "kind": "dialogue"},
    ]
    # Broadcast speech observes the departure tick's pre-move origin and co-located witnesses
    # (SPEAK_TO rules; kael is the actor, barris and marta are witnesses).
    event = await _rows(
        seeded,
        "MATCH (e:Event {key: $key})-[o:OCCURRED_AT]->(l:Location) "
        "RETURN e.kind AS kind, e.visibility AS visibility, e.tick AS tick, "
        "e.actor_key AS actor_key, e.summary AS summary, l.key AS location",
        key=event_key,
    )
    assert event == [
        {
            "kind": "dialogue",
            "visibility": "PUBLIC",
            "tick": 3,
            "actor_key": "kael",
            "summary": "Wychodzę na rynek.",
            "location": "karczma",
        }
    ]
    assert await _participants(seeded, event_key) == {
        "barris": "witness",
        "kael": "actor",
        "marta": "witness",
    }
    # The attached line adds no trust of its own: no KNOWS delta, no CALLS claim.
    assert await _scalar(
        seeded,
        "MATCH (:Agent {key:'kael'})-[r:KNOWS]->(:Agent {key:'barris'}) RETURN r.trust",
    ) == pytest.approx(0.3)
    assert (
        await _scalar(
            seeded, "MATCH (:Agent {key:'kael'})-[:KNOWS]->(:Agent {key:'marta'}) RETURN count(*)"
        )
        == 0
    )
    assert await _scalar(seeded, "MATCH ()-[r:CALLS]->() RETURN count(r)") == 0


async def test_dialogue_carrying_turn_replay_is_a_noop_with_the_same_event_key(seeded: Any) -> None:
    raw = _raw(
        {"type": "PAY_GOLD", "target_agent_id": "a:barris", "amount": 1, "rationale": "płacę"},
        dialogue="Jeszcze raz dziękuję.",
        tick=4,
    )
    runner = _runner(seeded, [raw, raw])
    first = await runner.run("kael", 4)
    assert first.report.degraded is False
    assert first.decision is not None
    event_key = f"e_{SESSION}:4:kael:speak:2"
    assert event_key in first.report.appended_speech
    graph_before = await _graph_version(seeded)
    gold_before = await _scalar(seeded, "MATCH (a:Agent {key:'kael'}) RETURN a.gold")

    # D55 replay seam: the recorded decision commits again by the same deterministic turn key and
    # is a no-op (no second Event, no second gold transfer, no dispatch).
    second = await runner.run_recorded("kael", 4, decision=first.decision)
    assert second.report.degraded is False
    assert second.command is None  # a replayed turn is not dispatched twice
    assert await _graph_version(seeded) == graph_before
    assert await _scalar(seeded, "MATCH (a:Agent {key:'kael'}) RETURN a.gold") == gold_before
    assert await _scalar(seeded, "MATCH (e:Event {key: $key}) RETURN count(e)", key=event_key) == 1


# -- D95-D2.3: next-tick stimulus for a MOVE_TO + dialogue witness set -----------------------


def _scripted(
    agent: str,
    action: dict[str, object],
    *,
    tick: int,
    dialogue: str | None = None,
) -> str:
    payload: dict[str, object] = {
        "schema_version": "1.0",
        "decision_id": "00000000-0000-4000-8000-000000000001",
        "session_id": SESSION,
        "tick_id": tick,
        "agent_id": agent,
        "context_id": "00000000-0000-4000-8000-000000000002",
        "action": action,
        "rationale": "działanie z wypowiedzią",
    }
    if dialogue is not None:
        payload["dialogue"] = dialogue
    return json.dumps(payload, ensure_ascii=False)


def _event(queue: EventQueue, agent: str, tick: int) -> None:
    queue.ingest(
        ObservationEvent(
            event_id=uuid4(),
            session_id=SESSION,
            tick_id=tick,
            occurred_at=datetime.now(UTC),
            kind="AGENT_SPEECH",
            source="adapter",
            actor_id=agent,
        )
    )


class _RecordingScheduler(ActivationScheduler):
    def __init__(self) -> None:
        super().__init__()
        self.plans: list[ActivationPlan] = []
        self.seen_events: list[tuple[ObservationEvent, ...]] = []

    def activate(
        self,
        agents: Sequence[str],
        states: Mapping[str, Any] | None,
        events: Sequence[ObservationEvent],
        tick: int,
        signals: Mapping[str, AgentSignals] | None = None,
    ) -> ActivationPlan:
        plan = super().activate(agents, states, events, tick, signals=signals)
        self.plans.append(plan)
        self.seen_events.append(tuple(events))
        return plan


class _MoveDialogueInference:
    """Deterministic scripted model: kael leaves karczma with a spoken line on tick 0."""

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
            content = _scripted(
                "kael",
                {"type": "MOVE_TO", "target_location_id": "l:rynek", "rationale": "idę"},
                dialogue="Wychodzę na rynek.",
                tick=tick,
            )
        else:
            content = _scripted(
                agent or "kael",
                {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"},
                tick=tick,
            )
        return InferenceOutcome(content=content, attempts=1)


def _tick_engine(
    driver: Any,
    tmp_path: Path,
    *,
    queue: EventQueue,
    inference: _MoveDialogueInference,
    scheduler: ActivationScheduler,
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
    return TickEngine(
        adapter=NullAdapter(),
        event_queue=queue,
        trace=TraceWriter(tmp_path / "trace-d95-move.jsonl"),
        session_seed=42,
        agents=list(AGENTS),
        session_id=SESSION,
        scheduler=scheduler,
        repository=repo,
        writer=Writer(driver),
        turn_runner=runner,
        ambient_beats=[],
    )


async def test_move_to_with_dialogue_stimulates_colocated_witnesses_next_tick(
    seeded: Any, tmp_path: Path
) -> None:
    # kael and barris start in karczma; move marta there so the departure tick has two witnesses.
    await _move_agent(seeded, "marta", "karczma", 0)
    queue = EventQueue()
    _event(queue, "kael", 0)
    scheduler = _RecordingScheduler()
    inference = _MoveDialogueInference()
    engine = _tick_engine(seeded, tmp_path, queue=queue, inference=inference, scheduler=scheduler)
    try:
        reports = await engine.run(0, 2)
    finally:
        engine.trace.close()

    assert [r.status for r in reports] == ["COMMIT", "COMMIT"]
    assert engine.stimulus_errors == []
    assert all(not a.degraded for r in reports for a in r.agents)

    # The tick-0 MOVE_TO + dialogue speech Event carries the pre-move origin and witnesses.
    event_key = f"e_{SESSION}:0:kael:speak:0"
    assert await _participants(seeded, event_key) == {
        "barris": "witness",
        "kael": "actor",
        "marta": "witness",
    }
    assert (
        await _scalar(
            seeded,
            "MATCH (e:Event {key: $key})-[:OCCURRED_AT]->(l:Location) RETURN l.key",
            key=event_key,
        )
        == "karczma"
    )

    # Tick 1 receives one AGENT_SPEECH stimulus targeting the co-located witnesses, not kael.
    stimuli = [
        event
        for event in scheduler.seen_events[1]
        if event.kind == "AGENT_SPEECH" and event.actor_id == "kael"
    ]
    assert len(stimuli) == 1
    stimulus = stimuli[0]
    assert stimulus.target_ids == ("barris", "marta")
    assert "kael" not in stimulus.target_ids
    assert stimulus.payload == {"summary": "Wychodzę na rynek."}
    assert "event" in scheduler.plans[1].reasons["barris"]
    assert "event" in scheduler.plans[1].reasons["marta"]
