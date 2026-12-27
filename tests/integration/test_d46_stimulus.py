"""D46-T1 integration: committed SPEAK_TO stimulates target and witness on the next tick."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from socius_engine.domain import ActivationPlan, ObservationEvent
from socius_engine.graph import GraphRAGRetriever, GraphRepository
from socius_engine.graph.writer import Writer
from socius_engine.inference import InferenceOutcome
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

AGENTS = ["kael", "barris", "marta"]
SESSION = "d46:stimulus-it"
UTTERANCE = "Barris, oddaj dług przed zmrokiem."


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


def _decision(agent: str, action: dict[str, Any]) -> str:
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


def _wait(agent: str) -> str:
    return _decision(agent, {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"})


def _speak(agent: str, target: str, dialogue: str) -> str:
    return _decision(
        agent,
        {
            "type": "SPEAK_TO",
            "target_agent_id": f"a:{target}",
            "dialogue": dialogue,
            "rationale": "mówię",
        },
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


class _PromptInference:
    """Deterministic scripted model: kael speaks on tick 0, everyone else waits."""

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
            content = _speak("kael", "barris", UTTERANCE)
        else:
            content = _wait(agent or "kael")
        return InferenceOutcome(content=content, attempts=1)


def _engine(
    driver: Any,
    tmp_path: Path,
    *,
    queue: EventQueue,
    inference: _PromptInference,
    scheduler: ActivationScheduler,
    name: str = "trace.jsonl",
) -> tuple[TickEngine, GraphRepository]:
    repo = GraphRepository(driver)
    runner = TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=inference,
        gatekeeper=TransactionGatekeeper(repo, Writer(driver)),
        executor=ActionExecutor(),
        context_builder=ContextBuilder(budget_tokens=2000),
        session_id=SESSION,
    )
    engine = TickEngine(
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
    )
    return engine, repo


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
                key: 'dorian', id: 'd46_dorian', label: 'Agent', name: 'Dorian',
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


async def test_committed_speak_stimulates_target_and_witness_next_tick(seeded, tmp_path: Path):
    # kael + barris + marta in karczma (marta is a witness); dorian in rynek is unrelated.
    await _move_agent(seeded, "marta", "karczma", 0)
    await _create_dorian(seeded)
    queue = EventQueue()
    _event(queue, "kael", 0)
    inference = _PromptInference()
    scheduler = _RecordingScheduler()
    engine, _repo = _engine(seeded, tmp_path, queue=queue, inference=inference, scheduler=scheduler)
    try:
        reports = await engine.run(0, 2)
    finally:
        engine.trace.close()

    assert [r.status for r in reports] == ["COMMIT", "COMMIT"]
    assert engine.stimulus_errors == []
    assert all(not a.degraded for r in reports for a in r.agents)

    # Tick 1 received exactly one stimulus for the speech with listener + witness targets.
    assert len(scheduler.seen_events[1]) == 1
    stimulus = scheduler.seen_events[1][0]
    assert stimulus.actor_id == "kael"
    assert stimulus.target_ids == ("barris", "marta")
    assert stimulus.payload == {"summary": UTTERANCE}

    # Target and witness wake with an "event" reason; the unrelated agent is not stimulated.
    reasons = scheduler.plans[1].reasons
    assert "event" in reasons["barris"]
    assert "event" in reasons["marta"]
    assert "event" not in reasons.get("dorian", "")
    assert "dorian" not in scheduler.plans[1].active

    # The summary reaches the target's and witness's prompts in ZDARZENIA; the witness sees the
    # stranger placeholder instead of the untold true name (D93).
    barris_prompt = inference.prompts[(1, "barris")]
    assert UTTERANCE in barris_prompt
    assert any(
        line.startswith("ZDARZ t=1") and UTTERANCE in line for line in barris_prompt.splitlines()
    )
    marta_prompt = inference.prompts[(1, "marta")]
    assert "Barris" not in marta_prompt
    assert "nieznajomy, oddaj dług przed zmrokiem." in marta_prompt
    assert any(
        line.startswith("ZDARZ t=1") and "nieznajomy, oddaj dług przed zmrokiem." in line
        for line in marta_prompt.splitlines()
    )


async def test_replaying_the_same_tick_enqueues_one_stimulus(seeded, tmp_path: Path):
    await _move_agent(seeded, "marta", "karczma", 0)
    queue = EventQueue()
    _event(queue, "kael", 0)
    engine, _repo = _engine(
        seeded,
        tmp_path,
        queue=queue,
        inference=_PromptInference(),
        scheduler=_RecordingScheduler(),
    )
    try:
        first = await engine.run_tick(0)
        depth_after_first = queue.depth
        second = await engine.run_tick(0)
    finally:
        engine.trace.close()

    assert first.status == "COMMIT" and second.status == "COMMIT"
    assert depth_after_first == 1
    assert queue.depth == 1
    events = await queue.freeze(1)
    assert len(events) == 1
    assert events[0].target_ids == ("barris", "marta")
    assert engine.stimulus_errors == []
