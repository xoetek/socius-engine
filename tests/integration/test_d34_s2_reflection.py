"""D34 integration: a real System 2 reflection commits, replays, and survives an S1 advance.

Requires the ``seeded`` Neo4j fixture. These tests drive the product ``TransactionGatekeeper`` and
``Writer``; the S2 commit is asserted on the graph (a ``reflection`` Event) and on the audit ledger
(distinct ``_TurnAudit.turn_key`` for S1 and S2).
"""

from __future__ import annotations

import asyncio
import json
import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from socius_engine.domain import ObservationEvent
from socius_engine.graph import GraphRAGRetriever, GraphRepository
from socius_engine.graph.writer import Writer
from socius_engine.inference import InferenceOutcome, MockInference
from socius_engine.orchestrator import (
    ActionExecutor,
    ContextBuilder,
    EventQueue,
    MemorySynthesizer,
    TickEngine,
    TransactionGatekeeper,
    TurnRunner,
)
from socius_engine.orchestrator.gatekeeper import (
    S2_LEASE_OWNER,
    S2_TURN_NAMESPACE,
)
from socius_engine.simulation import NullAdapter
from socius_engine.telemetry import TraceWriter

SESSION = "run:34"
SUMMARY = "Kael rozważa, jak spłacić dług Barrisowi."
REFLECTION = json.dumps(
    {
        "kind": "REFLECTION",
        "summary": SUMMARY,
        "scope": "AGENT",
        "agent_id": "kael",
    },
    ensure_ascii=False,
)


def _wait_json(agent: str) -> str:
    return json.dumps(
        {
            "schema_version": "1.0",
            "decision_id": "00000000-0000-4000-8000-000000000001",
            "session_id": SESSION,
            "tick_id": 0,
            "agent_id": agent,
            "context_id": "00000000-0000-4000-8000-000000000002",
            "action": {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"},
            "rationale": "obserwuje",
        },
        ensure_ascii=False,
    )


def _activate_kael(queue: EventQueue, tick: int = 0) -> None:
    queue.ingest(
        ObservationEvent(
            event_id=uuid.uuid4(),
            session_id=SESSION,
            tick_id=tick,
            occurred_at=datetime.now(UTC),
            kind="AGENT_SPEECH",
            source="adapter",
            actor_id="kael",
        )
    )


async def _wait_until(predicate: Callable[[], bool], timeout: float = 10.0) -> None:
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout
    while not predicate():
        assert loop.time() < deadline, "condition not reached in time"
        await asyncio.sleep(0.01)


async def _reflection_events(driver: Any, turn_id: str) -> list[dict[str, Any]]:
    async with driver.session() as session:
        result = await session.run(
            "MATCH (e:Event {kind: 'reflection'}) WHERE e.key CONTAINS $tid "
            "RETURN e.key AS key, e.kind AS kind, e.summary AS summary, "
            "e.actor_key AS actor_key, e.tick AS tick",
            tid=turn_id,
        )
        return [dict(record) async for record in result]


async def _audit_keys(driver: Any) -> set[str]:
    async with driver.session() as session:
        result = await session.run("MATCH (t:_TurnAudit) RETURN t.turn_key AS k")
        return {str(record["k"]) async for record in result}


async def test_s2_reflection_commits_with_distinct_identity_and_replays(seeded, tmp_path: Path):
    repo = GraphRepository(seeded)
    writer = Writer(seeded)
    queue = EventQueue()
    _activate_kael(queue, 0)
    trace = TraceWriter(tmp_path / "trace.jsonl")
    s1_runner = TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=MockInference([_wait_json("kael")]),
        gatekeeper=TransactionGatekeeper(repo, writer),
        executor=ActionExecutor(),
        context_builder=ContextBuilder(budget_tokens=1200),
        session_id=SESSION,
    )
    synth = MemorySynthesizer(
        repository=repo,
        gatekeeper=TransactionGatekeeper(
            repo,
            writer,
            lease_owner=S2_LEASE_OWNER,
            turn_namespace=S2_TURN_NAMESPACE,
        ),
        inference=MockInference([REFLECTION, REFLECTION]),
        session_id=SESSION,
        every_n_ticks=1,
    )
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=queue,
        trace=trace,
        session_seed=34,
        agents=["kael"],
        session_id=SESSION,
        repository=repo,
        writer=writer,
        turn_runner=s1_runner,
        synthesizer=synth,
    )
    await engine.adapter.initialize_world({}, seed=34)
    await engine.run(0, 1)
    trace.close()

    await _wait_until(
        lambda: (
            synth.calls >= 1
            and (synth.last_outcome is not None or bool(synth.rejected) or bool(synth.errors))
        )
    )
    assert synth.rejected == [] and synth.errors == []

    assert synth.replayed == 0
    assert len(synth.committed) == 1
    assert synth.last_outcome is not None and synth.last_outcome.replayed is False

    s1_turn_id = f"{SESSION}:0:kael"
    s2_turn_id = f"{SESSION}:{S2_TURN_NAMESPACE}:0:kael"
    assert s2_turn_id != s1_turn_id

    events = await _reflection_events(seeded, s2_turn_id)
    assert len(events) == 1
    event = events[0]
    assert event["kind"] == "reflection"
    assert event["actor_key"] == "kael"
    assert event["tick"] == 0
    assert event["summary"] == SUMMARY
    assert s2_turn_id in event["key"]

    audit_keys = await _audit_keys(seeded)
    assert s1_turn_id in audit_keys
    assert s2_turn_id in audit_keys

    # The same S2 turn key replays: no write, no second Event, honest accounting.
    committed_before = list(synth.committed)
    last_committed_before = synth.last_committed
    graph_version_before = (await repo.world_state())["graph_version"]

    replayed_proposal = await synth.run(0, agent_key="kael")
    assert replayed_proposal is None
    assert synth.replayed == 1
    assert synth.committed == committed_before
    assert synth.last_committed == last_committed_before
    assert synth.last_outcome is not None and synth.last_outcome.replayed is True
    assert (await repo.world_state())["graph_version"] == graph_version_before
    assert len(await _reflection_events(seeded, s2_turn_id)) == 1


async def test_s2_commit_succeeds_after_an_s1_turn_advances_the_graph(seeded):
    """D34-T3 policy: fresh S2 snapshot + ``strict_graph_version=False`` graph-version guard."""
    repo = GraphRepository(seeded)
    writer = Writer(seeded)
    graph_version_before = (await repo.world_state())["graph_version"]

    s1_runner = TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=MockInference([_wait_json("barris")]),
        gatekeeper=TransactionGatekeeper(repo, writer),
        executor=ActionExecutor(),
        context_builder=ContextBuilder(budget_tokens=1200),
        session_id=SESSION,
    )

    class _AdvancingInference:
        """Commits an S1 idle turn for barris during generate(), after the S2 snapshot."""

        def __init__(self) -> None:
            self.inner = MockInference([REFLECTION])
            self.ran_s1 = False

        async def generate(self, messages: Any, **kwargs: Any) -> InferenceOutcome:
            if not self.ran_s1:
                self.ran_s1 = True
                s1_result = await s1_runner.run("barris", 0)
                assert s1_result.report.degraded is False, s1_result.report.errors
            return await self.inner.generate(messages, **kwargs)

    inference = _AdvancingInference()
    synth = MemorySynthesizer(
        repository=repo,
        gatekeeper=TransactionGatekeeper(
            repo,
            writer,
            lease_owner=S2_LEASE_OWNER,
            turn_namespace=S2_TURN_NAMESPACE,
        ),
        inference=inference,  # type: ignore[arg-type]
        session_id=SESSION,
        every_n_ticks=1,
    )

    proposal = await synth.run(0, agent_key="kael")

    assert proposal is not None
    assert inference.ran_s1 is True
    assert synth.rejected == [] and synth.errors == []
    assert synth.last_outcome is not None
    assert synth.last_outcome.replayed is False
    # one S1 commit (barris) + one S2 commit (kael)
    assert synth.last_outcome.graph_version_after == graph_version_before + 2

    s2_turn_id = f"{SESSION}:{S2_TURN_NAMESPACE}:0:kael"
    events = await _reflection_events(seeded, s2_turn_id)
    assert len(events) == 1
    assert events[0]["actor_key"] == "kael"
    assert events[0]["summary"] == SUMMARY
