"""D34: System 2 reflection identity, honest accounting and digest stability (T4).

The S2 synthesizer used to reuse S1's ``session:tick:agent`` turn key, so its commit replayed as a
silent no-op while still being counted as committed. These tests pin the distinct identity/lease,
the replay-aware accounting and the digest's independence from S2 task timing.
"""

from __future__ import annotations

import asyncio
import json
import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from socius_engine.domain import (
    AgentDecision,
    TickReport,
    ValidatedAction,
    WaitAction,
    WriteOutcome,
)
from socius_engine.graph.snapshot import GraphContext, GraphNode, LockToken
from socius_engine.inference import InferenceOutcome, MockInference
from socius_engine.orchestrator import EventQueue, TickEngine
from socius_engine.orchestrator.gatekeeper import (
    S1_LEASE_OWNER,
    S1_TURN_NAMESPACE,
    S2_LEASE_OWNER,
    S2_TURN_NAMESPACE,
    TransactionGatekeeper,
    TurnResult,
    turn_id_for,
)
from socius_engine.orchestrator.synthesizer import MemorySynthesizer
from socius_engine.simulation import NullAdapter
from socius_engine.telemetry import TraceWriter

REFLECTION = json.dumps(
    {
        "kind": "REFLECTION",
        "summary": "Kael rozważa spłatę długu.",
        "scope": "AGENT",
    },
    ensure_ascii=False,
)


def _decision(session: str = "run:42", tick: int = 0, agent: str = "kael") -> AgentDecision:
    return AgentDecision(
        decision_id=uuid.uuid4(),
        session_id=session,
        tick_id=tick,
        agent_id=agent,
        context_id=uuid.uuid4(),
        action=WaitAction(type="WAIT", duration_ticks=1, rationale="obserwuje"),
        rationale="obserwuje",
    )


def _ctx() -> GraphContext:
    return GraphContext(
        root_key="kael",
        tick=0,
        depth=2,
        graph_version=1,
        nodes=(GraphNode(key="kael", label="Agent", props={"version": 1}),),
        edges=(),
        lock_tokens={"Agent:kael": LockToken(version=1, updated_tick=0)},
    )


# -- T1: distinct turn identity and lease owner --------------------------------


def test_s1_s2_turn_identities_and_lease_owners_are_distinct() -> None:
    decision = _decision()
    ctx = _ctx()
    s1_gate = TransactionGatekeeper(object(), object())  # type: ignore[arg-type]
    s2_gate = TransactionGatekeeper(
        object(),  # type: ignore[arg-type]
        object(),  # type: ignore[arg-type]
        lease_owner=S2_LEASE_OWNER,
        turn_namespace=S2_TURN_NAMESPACE,
    )

    s1_turn = s1_gate._to_validated_turn(ctx, decision)
    s2_turn = s2_gate._to_validated_turn(ctx, decision)

    old_form = f"{decision.session_id}:{decision.tick_id}:{decision.agent_id}"
    assert s1_turn.turn_id == old_form
    assert s1_turn.turn_id == turn_id_for(decision)
    assert s2_turn.turn_id != s1_turn.turn_id
    assert S2_TURN_NAMESPACE in s2_turn.turn_id
    assert s2_turn.turn_id == turn_id_for(decision, namespace=S2_TURN_NAMESPACE)
    assert s2_turn.turn_id == (
        f"{decision.session_id}:{S2_TURN_NAMESPACE}:{decision.tick_id}:{decision.agent_id}"
    )
    assert s1_gate.turn_namespace == S1_TURN_NAMESPACE
    assert s1_gate.lease_owner == S1_LEASE_OWNER == "worker-0"
    assert s2_gate.lease_owner == S2_LEASE_OWNER
    assert s2_gate.lease_owner != s1_gate.lease_owner
    # the namespace split does not move per-node optimistic guards
    assert s1_turn.expected_versions == s2_turn.expected_versions == {"Agent:kael": 1}


class _RecordingWriter:
    def __init__(self) -> None:
        self.turns: list[Any] = []
        self.owners: list[str] = []

    async def commit_turn(
        self,
        turn: Any,
        *,
        lease_owner: str = "",
        lease_ttl_ticks: int = 2,
        decision_id: str | None = None,
    ) -> WriteOutcome:
        self.turns.append(turn)
        self.owners.append(lease_owner)
        return WriteOutcome(
            turn_id=turn.turn_id,
            replayed=False,
            graph_version_after=turn.graph_version + 1,
        )


async def test_commit_turn_honours_per_call_namespace_and_lease_override() -> None:
    writer = _RecordingWriter()
    gate = TransactionGatekeeper(object(), writer)  # type: ignore[arg-type]
    decision = _decision()
    result = await gate.commit_turn(
        _ctx(),
        decision,
        actions=(ValidatedAction(kind="reflect", params={"summary": "x"}),),
        strict_graph_version=False,
        turn_namespace=S2_TURN_NAMESPACE,
        lease_owner=S2_LEASE_OWNER,
    )

    assert result.outcome.replayed is False
    assert writer.owners == [S2_LEASE_OWNER]
    turn = writer.turns[0]
    assert turn.turn_id == turn_id_for(decision, namespace=S2_TURN_NAMESPACE)
    assert turn.strict_graph_version is False
    assert turn.expected_versions == {"Agent:kael": 1}


# -- T2: honest replay accounting ---------------------------------------------


class _Repo:
    async def ego_subgraph(self, *a: Any, **k: Any) -> GraphContext:
        return GraphContext(
            root_key="kael",
            tick=0,
            depth=2,
            graph_version=3,
            nodes=(GraphNode(key="f_1", label="Fact", props={"truth": "objective"}),),
            edges=(),
            lock_tokens={},
        )


class _StubGatekeeper:
    def __init__(self, *, replayed: bool) -> None:
        self.replayed = replayed
        self.kwargs: list[dict[str, Any]] = []

    async def commit_turn(self, ctx: Any, decision: Any, **kw: Any) -> TurnResult:
        self.kwargs.append(kw)
        return TurnResult(
            outcome=WriteOutcome(
                turn_id=f"{decision.session_id}:{S2_TURN_NAMESPACE}:"
                f"{decision.tick_id}:{decision.agent_id}",
                replayed=self.replayed,
                graph_version_after=4,
                events_created=0 if self.replayed else 1,
            ),
            attempts=1,
        )


def _synth(gatekeeper: Any, *, every_n_ticks: int = 1) -> MemorySynthesizer:
    return MemorySynthesizer(
        repository=_Repo(),  # type: ignore[arg-type]
        gatekeeper=gatekeeper,
        inference=MockInference([REFLECTION]),
        session_id="run:42",
        every_n_ticks=every_n_ticks,
    )


async def test_replayed_commit_is_not_counted_as_committed() -> None:
    gate = _StubGatekeeper(replayed=True)
    synth = _synth(gate)

    staged = await synth.run(0, agent_key="kael")
    assert staged is not None
    assert gate.kwargs == []  # D47-T2: run stages only
    result = await synth.commit_staged()

    assert result is None
    assert synth.committed == []
    assert synth.replayed == 1
    assert synth.last_committed is None
    assert synth.last_outcome is not None and synth.last_outcome.replayed is True
    assert synth.commit_outcomes == []
    assert synth.rejected == []
    assert synth.errors == []

    call = gate.kwargs[0]
    assert call["strict_graph_version"] is False
    assert call["turn_namespace"] == S2_TURN_NAMESPACE
    assert call["lease_owner"] == S2_LEASE_OWNER
    assert call["actions"][0].kind == "reflect"


async def test_real_commit_is_validated_and_outcome_recorded() -> None:
    gate = _StubGatekeeper(replayed=False)
    synth = _synth(gate)

    staged = await synth.run(0, agent_key="kael")
    assert staged is not None and staged.status == "VALIDATED"
    assert gate.kwargs == []
    proposal = await synth.commit_staged()

    assert proposal is not None and proposal.status == "VALIDATED"
    assert synth.replayed == 0
    assert len(synth.committed) == 1 and synth.committed[0].status == "VALIDATED"
    assert synth.last_committed is not None
    assert len(synth.commit_outcomes) == 1
    assert synth.commit_outcomes[0].replayed is False
    assert synth.last_outcome is not None and synth.last_outcome.replayed is False
    assert synth.rejected == [] and synth.errors == []

    call = gate.kwargs[0]
    assert call["strict_graph_version"] is False
    assert call["turn_namespace"] == S2_TURN_NAMESPACE
    assert call["lease_owner"] == S2_LEASE_OWNER


# -- T3: digest stability ------------------------------------------------------


def _tick_report(**overrides: Any) -> TickReport:
    base: dict[str, Any] = {
        "session_id": "run:42",
        "tick_id": 0,
        "status": "COMMIT",
        "rng_seed": 42,
        "graph_version_before": 0,
        "graph_version_after": 1,
        "trace_id": "run:42:tick:0",
        "started_at": datetime.now(UTC),
        "finished_at": datetime.now(UTC),
    }
    base.update(overrides)
    return TickReport(**base)


def test_system2_counters_are_excluded_from_the_deterministic_digest() -> None:
    quiet = _tick_report(
        system2_calls=0,
        system2_committed=0,
        system2_rejected=0,
        system2_errors=0,
        system2_skipped=0,
        system2_replayed=0,
    )
    busy = _tick_report(
        system2_calls=7,
        system2_committed=3,
        system2_rejected=2,
        system2_errors=1,
        system2_skipped=5,
        system2_replayed=4,
    )

    assert quiet.deterministic_digest() == busy.deterministic_digest()
    # the counters stay on the report as observability
    assert busy.system2_calls == 7
    assert busy.system2_committed == 3
    assert busy.system2_rejected == 2
    assert busy.system2_errors == 1
    assert busy.system2_skipped == 5
    assert busy.system2_replayed == 4
    # sanity: a replay-relevant field still moves the digest
    moved = quiet.model_copy(update={"graph_version_after": 2})
    assert quiet.deterministic_digest() != moved.deterministic_digest()


class _NonReplayGatekeeper:
    def __init__(self) -> None:
        self.calls = 0

    async def commit_turn(self, ctx: Any, decision: Any, **kw: Any) -> TurnResult:
        self.calls += 1
        return TurnResult(
            outcome=WriteOutcome(turn_id="s2-turn", replayed=False, graph_version_after=1),
            attempts=1,
        )


class _HeldInference:
    """Holds the S2 reflection pending until ``release`` is set."""

    def __init__(self, content: str) -> None:
        self.content = content
        self.started = asyncio.Event()
        self.release = asyncio.Event()

    async def generate(self, *a: Any, **kw: Any) -> InferenceOutcome:
        self.started.set()
        await self.release.wait()
        return InferenceOutcome(content=self.content, attempts=1)


async def _wait_until(predicate: Callable[[], bool], timeout: float = 2.0) -> None:
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout
    while not predicate():
        assert loop.time() < deadline, "condition not reached in time"
        await asyncio.sleep(0.001)


def _engine(tmp_path: Any, name: str, synth: MemorySynthesizer) -> tuple[TickEngine, TraceWriter]:
    trace = TraceWriter(tmp_path / f"{name}.jsonl")
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=trace,
        session_seed=42,
        agents=["kael"],
        session_id="run:42",
        synthesizer=synth,
    )
    return engine, trace


async def test_digest_is_independent_of_s2_task_completion_timing(tmp_path: Any) -> None:
    # Session A: the S2 task completes before tick 1's barrier, so its commit happens there.
    synth_a = _synth(_NonReplayGatekeeper(), every_n_ticks=10)
    engine_a, trace_a = _engine(tmp_path, "a", synth_a)
    report_a0 = await engine_a.run_tick(0)
    await _wait_until(lambda: synth_a.has_staged)
    report_a1 = await engine_a.run_tick(1)
    assert report_a1.system2_committed == 1
    trace_a.close()

    # Session B: the same S2 task is still held pending when tick 1's barrier runs (a skip).
    held = _HeldInference(REFLECTION)
    synth_b = MemorySynthesizer(
        repository=_Repo(),  # type: ignore[arg-type]
        gatekeeper=_NonReplayGatekeeper(),  # type: ignore[arg-type]
        inference=held,  # type: ignore[arg-type]
        session_id="run:42",
        every_n_ticks=10,
    )
    engine_b, trace_b = _engine(tmp_path, "b", synth_b)
    report_b0 = await engine_b.run_tick(0)
    await _wait_until(held.started.is_set)
    assert synth_b.committed == []
    report_b1 = await engine_b.run_tick(1)
    assert synth_b.committed == []  # still pending while tick 1 was reported
    assert report_b1.system2_skipped >= 1
    trace_b.close()

    # Tick 1 counters honestly differ, but the digest does not depend on S2 timing.
    assert report_a1.system2_committed == 1
    assert report_b1.system2_committed == 0
    assert report_a1.deterministic_digest() == report_b1.deterministic_digest()
    assert report_a0.deterministic_digest() == report_b0.deterministic_digest()

    held.release.set()
    await _wait_until(lambda: synth_b.has_staged)
    committed = await synth_b.commit_staged()
    assert committed is not None
