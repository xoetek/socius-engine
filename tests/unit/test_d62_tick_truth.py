"""D62: tick plumbing truth (stage_ms/conflicts/commit_tx_id), conflict diagnostics,
E_CONTEXT_STALE live, and the single utterance/dialogue alias path.

Unit tests only (no Neo4j/Docker): real TickEngine with NullAdapter and lightweight fake
gatekeepers/retrievers for the turn and participant paths.
"""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

import pytest

from socius_engine.domain import (
    AgentDecision,
    AgentTurnReport,
    ConflictPolicy,
    ErrorCode,
    RejectedAttempt,
    TickReport,
    TurnRejected,
    WaitAction,
)
from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode
from socius_engine.inference import InferenceOutcome
from socius_engine.orchestrator import EventQueue, SemanticValidator, TickEngine
from socius_engine.orchestrator.context_builder import BuiltContext
from socius_engine.orchestrator.turn import PreparedTurn, TurnRunner
from socius_engine.simulation import NullAdapter
from socius_engine.telemetry import TraceWriter

VALID_WAIT = json.dumps(
    {
        "action": {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"},
        "rationale": "obserwuje",
    },
    ensure_ascii=False,
)


# -- shared fakes --------------------------------------------------------------


class _Repo:
    def __init__(self, *, graph_version: int = 1, agents: tuple[str, ...] = ("kael",)) -> None:
        self.retrieves = 0
        self.graph_version = graph_version
        self.agents = agents

    async def open_tasks(self, *_a: Any, **_kw: Any) -> list[dict[str, Any]]:
        return []

    async def recent_events(self, *_a: Any, **_kw: Any) -> list[dict[str, Any]]:
        return []

    async def routes(self) -> list[Any]:
        return []

    async def activation_signals(self, tick: int) -> list[dict[str, Any]]:
        return [
            {
                "agent": agent,
                "last_think_tick": 0,
                "next_think_tick": 0,
                "task_due_in": None,
                "mood_delta": 0.0,
                "co_located": 0,
                "social": 0.5,
                "purpose": 0.5,
            }
            for agent in self.agents
        ]

    async def world_state(self) -> dict[str, Any]:
        return {"tick": 0, "graph_version": self.graph_version, "seed": 1}


class _Retriever:
    def __init__(self, repo: _Repo, *, graph_version: int | None = None) -> None:
        self.repository = repo
        self._fixed_version = graph_version

    async def retrieve(self, agent_key: str, tick: int, **_kw: Any) -> GraphContext:
        self.repository.retrieves += 1
        version = (
            self._fixed_version
            if self._fixed_version is not None
            else self.repository.graph_version
        )
        ctx = GraphContext(
            root_key=agent_key,
            tick=tick,
            depth=2,
            graph_version=version,
            nodes=(
                GraphNode(
                    key="kael", label="Agent", props={"name": "Kael", "visibility": "PUBLIC"}
                ),
                GraphNode(
                    key="barris", label="Agent", props={"name": "Barris", "visibility": "PUBLIC"}
                ),
                GraphNode(
                    key="karczma",
                    label="Location",
                    props={"name": "Karczma", "visibility": "PUBLIC"},
                ),
            ),
            edges=(
                GraphEdge(type="LOCATED_IN", source="kael", target="karczma", props={}),
                GraphEdge(type="LOCATED_IN", source="barris", target="karczma", props={}),
            ),
        )
        if self._fixed_version is None:
            self.repository.graph_version += 1
        return ctx


class _RecordingInference:
    def __init__(self, content: str = VALID_WAIT) -> None:
        self.content = content
        self.messages: list[list[dict[str, str]]] = []

    async def probe(self) -> Any:
        return SimpleNamespace(
            model="mock",
            supports_json_schema=True,
            supports_json_object=True,
            supports_grammar=False,
        )

    async def generate(self, messages: list[dict[str, str]], **_kw: Any) -> InferenceOutcome:
        self.messages.append([dict(message) for message in messages])
        return InferenceOutcome(content=self.content, attempts=1)


class _Gatekeeper:
    """Scripted commit outcomes: each entry is ``None`` (commit) or a TurnRejected."""

    def __init__(self, outcomes: list[TurnRejected | None] | None = None) -> None:
        self._outcomes = list(outcomes or [])
        self.calls: list[tuple[int, str]] = []

    async def commit_turn(self, ctx: GraphContext, decision: Any, **_kw: Any) -> Any:
        self.calls.append((ctx.graph_version, decision.action.type))
        outcome = self._outcomes.pop(0) if self._outcomes else None
        if outcome is not None:
            raise outcome
        return SimpleNamespace(
            outcome=SimpleNamespace(
                replayed=False,
                turn_id=f"t:{decision.tick_id}:{decision.agent_id}",
                graph_version_after=ctx.graph_version + 1,
            ),
            dropped_proposals=(),
        )


class _Executor:
    def to_command(self, decision: Any, *, commit_tx_id: str, graph_version: int) -> Any:
        return SimpleNamespace(
            decision_id=decision.decision_id,
            turn_id=commit_tx_id,
            graph_version=graph_version,
        )


def _built(ctx: GraphContext) -> BuiltContext:
    return BuiltContext(
        text=f"CTX v{ctx.graph_version}",
        tokens=4,
        truncated=False,
        prompt_hash="0" * 64,
    )


def _turn_runner(
    *,
    outcomes: list[TurnRejected | None] | None = None,
    inference_content: str = VALID_WAIT,
    graph_version: int = 1,
    semantic: SemanticValidator | None = None,
) -> tuple[TurnRunner, _Repo, _RecordingInference, _Gatekeeper]:
    repo = _Repo(graph_version=graph_version)
    inference = _RecordingInference(inference_content)
    gatekeeper = _Gatekeeper(outcomes)
    runner = TurnRunner(
        retriever=_Retriever(repo),  # type: ignore[arg-type]
        inference=inference,  # type: ignore[arg-type]
        gatekeeper=gatekeeper,  # type: ignore[arg-type]
        executor=_Executor(),  # type: ignore[arg-type]
        context_renderer=_built,
        semantic=semantic,
        session_id="d62-unit",
    )
    return runner, repo, inference, gatekeeper


def _engine(
    tmp_path: Any,
    *,
    name: str = "trace.jsonl",
    session_id: str = "d62:1",
    agents: tuple[str, ...] = (),
    turn_runner: object | None = None,
    repository: object | None = None,
    writer: object | None = None,
    synthesizer: object | None = None,
    enable_planner: bool = False,
) -> TickEngine:
    return TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=TraceWriter(tmp_path / name),
        session_seed=42,
        agents=list(agents),
        session_id=session_id,
        turn_runner=turn_runner,
        repository=repository,
        writer=writer,
        synthesizer=synthesizer,
        enable_planner=enable_planner,
    )


def _base_report() -> TickReport:
    now = datetime(2026, 1, 1, tzinfo=UTC)
    return TickReport(
        session_id="d62",
        tick_id=0,
        status="COMMIT",
        rng_seed=42,
        graph_version_before=0,
        graph_version_after=1,
        agents=(AgentTurnReport(agent_id="kael", action_type="WAIT", attempts=1),),
        trace_id="d62:tick:0",
        started_at=now,
        finished_at=now,
    )


# -- D62-D1: stage_ms / conflicts / commit_tx_id -------------------------------


@pytest.mark.asyncio
async def test_clean_tick_reports_all_stage_ms_conflicts_and_commit_tx_id(tmp_path: Any) -> None:
    engine = _engine(tmp_path, agents=("kael",))
    try:
        report = await engine.run_tick(3)
    finally:
        engine.trace.close()

    assert report.status == "COMMIT"
    assert set(report.stage_ms) == {"observe", "activate", "turns", "commit", "dispatch"}
    assert all(isinstance(value, int) and value >= 0 for value in report.stage_ms.values())
    assert report.conflicts == {}
    assert report.commit_tx_id == "d62:1:tick:3:commit"

    other = _engine(tmp_path, name="other.jsonl", agents=("kael",))
    try:
        other_report = await other.run_tick(3)
    finally:
        other.trace.close()
    assert other_report.commit_tx_id == report.commit_tx_id
    assert other_report.deterministic_digest() == report.deterministic_digest()


@pytest.mark.asyncio
async def test_replay_tick_digest_equals_live_tick_digest(tmp_path: Any) -> None:
    live = _engine(tmp_path, name="live.jsonl", session_id="d62:replay", agents=("kael",))
    try:
        live_report = await live.run_tick(2)
    finally:
        live.trace.close()

    replay = _engine(tmp_path, name="replay.jsonl", session_id="d62:replay", agents=("kael",))
    try:
        replay_report = await replay.run_tick(
            2,
            replay=True,
            recorded_external=(),
            recorded_decisions={},
        )
    finally:
        replay.trace.close()

    assert replay_report.commit_tx_id == live_report.commit_tx_id
    assert replay_report.deterministic_digest() == live_report.deterministic_digest()


def test_stage_ms_conflicts_and_commit_tx_id_are_digest_excluded() -> None:
    base = _base_report()
    observability = base.model_copy(
        update={
            "stage_ms": {
                "observe": 11,
                "activate": 2,
                "turns": 5,
                "commit": 3,
                "dispatch": 0,
            },
            "conflicts": {"G3": 2, "node_cas": 1},
            "commit_tx_id": "another-session:tick:0:commit",
        }
    )
    assert observability.deterministic_digest() == base.deterministic_digest()
    control = base.model_copy(update={"degraded": True})
    assert control.deterministic_digest() != base.deterministic_digest()


# -- D62-D1/D2: conflict aggregation ------------------------------------------


@pytest.mark.asyncio
async def test_report_rejection_guards_roll_up_into_tick_conflicts(tmp_path: Any) -> None:
    report = AgentTurnReport(
        agent_id="kael",
        attempts=1,
        degraded=True,
        action_type="WAIT",
        rejected_attempts=(
            RejectedAttempt(
                attempt=1,
                error_code="E_STALE_SNAPSHOT",
                error_detail="guard=G3 node=graph_version expected=1 actual=2",
                guard="G3",
                node="graph_version",
                expected=1,
                actual=2,
            ),
            RejectedAttempt(
                attempt=1,
                error_code="E_STALE_SNAPSHOT",
                error_detail="guard=G4 node=graph_version expected=1 actual=2",
                guard="G4",
                node="graph_version",
                expected=1,
                actual=2,
            ),
            RejectedAttempt(
                attempt=1,
                error_code="E_STALE_SNAPSHOT",
                error_detail="guard=node_cas node=kael expected=3 actual=4",
                guard="node_cas",
                node="kael",
                expected=3,
                actual=4,
            ),
            RejectedAttempt(
                attempt=2,
                error_code="E_STALE_SNAPSHOT",
                error_detail="guard=node_cas node=kael expected=4 actual=5",
                guard="node_cas",
                node="kael",
                expected=4,
                actual=5,
            ),
        ),
    )

    class _Runner:
        def __init__(self) -> None:
            self.gatekeeper = None

        async def run(self, agent_id: str, tick_id: int, *, observations: Any = ()) -> Any:
            return SimpleNamespace(report=report, command=None)

    engine = _engine(tmp_path, agents=("kael",), turn_runner=_Runner())
    try:
        tick = await engine.run_tick(0)
    finally:
        engine.trace.close()

    assert tick.conflicts == {"G3": 1, "G4": 1, "node_cas": 2}


@pytest.mark.asyncio
async def test_engine_initiated_conflict_is_counted_once_with_report_conflicts(
    tmp_path: Any,
) -> None:
    class _CharacterGatekeeper:
        def __init__(self) -> None:
            self.calls = 0

        async def commit_turn(self, ctx: Any, decision: Any, **_kw: Any) -> Any:
            self.calls += 1
            raise TurnRejected(
                ErrorCode.E_LEASE_HELD,
                policy=ConflictPolicy.REJECT,
                expected="char-worker",
                actual="s1-worker",
                holder="s1-worker",
                guard="lease",
                node=decision.agent_id,
            )

    class _CharacterRepo(_Repo):
        async def activation_signals(self, tick: int) -> list[dict[str, Any]]:
            return []

        async def agent_core(self, agent_key: str, **_kw: Any) -> dict[str, Any]:
            return {
                "agent": {
                    "key": agent_key,
                    "mood": 0.6,
                    "energy": 0.8,
                    "social": 0.5,
                    "purpose": 0.5,
                    "version": 1,
                    "updated_tick": 0,
                },
                "location": None,
                "neighbours": [],
            }

    class _Writer:
        async def seal_tick(self, tick: int) -> None:
            return None

    gatekeeper = _CharacterGatekeeper()
    turn_report = AgentTurnReport(
        agent_id="kael",
        attempts=1,
        degraded=False,
        action_type="WAIT",
        rejected_attempts=(
            RejectedAttempt(
                attempt=1,
                error_code="E_STALE_SNAPSHOT",
                error_detail="guard=G3 node=graph_version expected=1 actual=2",
                guard="G3",
                node="graph_version",
                expected=1,
                actual=2,
            ),
        ),
    )

    class _Runner:
        def __init__(self) -> None:
            self.gatekeeper = gatekeeper

        async def run(self, agent_id: str, tick_id: int, *, observations: Any = ()) -> Any:
            return SimpleNamespace(report=turn_report, command=None)

    engine = _engine(
        tmp_path,
        agents=("kael",),
        turn_runner=_Runner(),
        repository=_CharacterRepo(agents=("kael",)),
        writer=_Writer(),
    )
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()

    assert gatekeeper.calls == 1
    assert report.conflicts == {"G3": 1, "lease": 1}
    assert any(
        "lease" in error and "holder=s1-worker" in error for error in engine.character_errors
    )


@pytest.mark.asyncio
async def test_s2_conflict_counts_merge_as_per_tick_delta(tmp_path: Any) -> None:
    class _ConflictSynth:
        def __init__(self) -> None:
            self.conflict_counts: dict[str, int] = {}
            self.barrier_calls = 0

        async def commit_staged(self) -> None:
            self.barrier_calls += 1
            self.conflict_counts["G3"] = self.conflict_counts.get("G3", 0) + 1

    synth = _ConflictSynth()
    engine = _engine(tmp_path, session_id="d62:s2", synthesizer=synth)
    try:
        first = await engine.run_tick(0)
        second = await engine.run_tick(1)
    finally:
        engine.trace.close()

    assert synth.barrier_calls == 2
    assert synth.conflict_counts == {"G3": 2}
    assert first.conflicts == {"G3": 1}
    assert second.conflicts == {"G3": 1}


# -- D62-D2: conflict tuple end to end through TurnRunner ----------------------


@pytest.mark.parametrize(
    ("guard", "code", "node", "expected", "actual"),
    [
        ("G3", ErrorCode.E_STALE_SNAPSHOT, "graph_version", 1, 2),
        ("G4", ErrorCode.E_STALE_SNAPSHOT, "graph_version", 2, 3),
        ("lease", ErrorCode.E_LEASE_HELD, "kael", "char-worker", "s1-worker"),
        ("node_cas", ErrorCode.E_STALE_SNAPSHOT, "kael", 3, 4),
        (
            "task_settled_guard",
            ErrorCode.E_TASK_ILLEGAL_TRANSITION,
            "t_debt",
            "settled",
            "unsettled",
        ),
        (
            "condition_item_at",
            ErrorCode.E_TASK_REQUIREMENT_UNMET,
            "t_debt",
            "met",
            "unmet",
        ),
        ("condition_at", ErrorCode.E_TASK_REQUIREMENT_UNMET, "t_debt", "met", "unmet"),
        (
            "condition_item_owned",
            ErrorCode.E_TASK_REQUIREMENT_UNMET,
            "t_debt",
            "met",
            "unmet",
        ),
        (
            "condition_debt_amount",
            ErrorCode.E_TASK_REQUIREMENT_UNMET,
            "t_debt",
            "met",
            "unmet",
        ),
    ],
)
@pytest.mark.asyncio
async def test_turn_rejection_carries_structured_conflict_for_each_guard(
    guard: str,
    code: ErrorCode,
    node: str,
    expected: int | str,
    actual: int | str,
) -> None:
    rejected = TurnRejected(
        code,
        policy=ConflictPolicy.REJECT,
        expected=expected,
        actual=actual,
        holder="holder-x",
        guard=guard,
        node=node,
    )
    runner, repo, _inference, gatekeeper = _turn_runner(outcomes=[rejected])
    prepared = await runner.prepare("kael", 0)
    result = await runner.run_prepared(prepared)

    assert result.report.degraded is True
    assert len(gatekeeper.calls) == 1
    assert repo.retrieves == 1
    record = result.report.rejected_attempts[-1]
    assert record.error_code == code.value
    assert record.guard == guard
    assert record.node == node
    assert record.expected == expected
    assert record.actual == actual
    assert record.holder == "holder-x"
    assert f"guard={guard}" in record.error_detail
    assert f"node={node}" in record.error_detail
    assert f"expected={expected}" in record.error_detail
    assert f"actual={actual}" in record.error_detail
    assert "holder=holder-x" in record.error_detail


@pytest.mark.asyncio
async def test_regenerate_retry_keeps_first_conflict_with_structured_fields() -> None:
    stale = TurnRejected(
        ErrorCode.E_STALE_SNAPSHOT,
        policy=ConflictPolicy.REGENERATE,
        expected=1,
        actual=2,
        holder="other-worker",
        guard="G3",
        node="graph_version",
    )
    runner, repo, _inference, gatekeeper = _turn_runner(outcomes=[stale, None])
    prepared = await runner.prepare("kael", 0)
    result = await runner.run_prepared(prepared)

    assert result.report.degraded is False
    assert result.report.conflict_retry == 1
    assert len(gatekeeper.calls) == 2
    assert repo.retrieves == 2
    conflict_records = [
        record
        for record in result.report.rejected_attempts
        if record.error_code == ErrorCode.E_STALE_SNAPSHOT.value
    ]
    assert len(conflict_records) == 1
    record = conflict_records[0]
    assert record.guard == "G3"
    assert record.node == "graph_version"
    assert record.expected == 1
    assert record.actual == 2
    assert record.holder == "other-worker"
    assert "guard=G3" in record.error_detail
    assert "node=graph_version" in record.error_detail
    assert "expected=1" in record.error_detail
    assert "actual=2" in record.error_detail


# -- D62-D3: E_CONTEXT_STALE is live ------------------------------------------


def test_semantic_validator_refuses_stale_context_version() -> None:
    decision = AgentDecision(
        decision_id=uuid4(),
        session_id="d62",
        tick_id=0,
        agent_id="kael",
        context_id=uuid4(),
        action=WaitAction(type="WAIT", duration_ticks=1, rationale="czekam"),
        rationale="czekam",
    )
    repo = _Repo(graph_version=2)
    ctx = GraphContext(
        root_key="kael",
        tick=0,
        depth=2,
        graph_version=2,
        nodes=(
            GraphNode(key="kael", label="Agent", props={"name": "Kael", "visibility": "PUBLIC"}),
        ),
    )
    validator = SemanticValidator()
    matched = validator.validate(
        decision, ctx, agent_id="kael", expected_graph_version=ctx.graph_version
    )
    assert matched.ok
    stale = validator.validate(decision, ctx, agent_id="kael", expected_graph_version=3)
    assert not stale.ok
    assert stale.report is not None
    assert stale.report.code is ErrorCode.E_CONTEXT_STALE
    # The repository fixture is only used to keep the test independent of live storage.
    assert repo.graph_version == 2


@pytest.mark.asyncio
async def test_turn_runner_refuses_stale_prepared_snapshot_with_context_stale() -> None:
    runner, _repo, _inference, gatekeeper = _turn_runner()
    prepared: PreparedTurn = await runner.prepare("kael", 0)
    assert prepared.expected_graph_version == prepared.ctx.graph_version
    stale_prepared = replace(
        prepared,
        expected_graph_version=prepared.ctx.graph_version + 1,
    )
    result = await runner.run_prepared(stale_prepared)

    assert result.report.degraded is True
    assert "E_CONTEXT_STALE" in (result.report.fallback_reason or "")
    assert gatekeeper.calls == []
    assert result.report.rejected_attempts
    assert all(
        record.error_code == ErrorCode.E_CONTEXT_STALE.value
        for record in result.report.rejected_attempts
    )


@pytest.mark.asyncio
async def test_player_validation_passes_matching_expected_graph_version() -> None:
    class _SpySemantic(SemanticValidator):
        def __init__(self) -> None:
            super().__init__()
            self.expected_versions: list[int | None] = []

        def validate(self, decision: Any, ctx: GraphContext, **kwargs: Any) -> Any:
            self.expected_versions.append(kwargs.get("expected_graph_version"))
            return super().validate(decision, ctx, **kwargs)

    spy = _SpySemantic()
    repo = _Repo(graph_version=9)
    runner = TurnRunner(
        retriever=_Retriever(repo, graph_version=9),  # type: ignore[arg-type]
        inference=_RecordingInference(),  # type: ignore[arg-type]
        gatekeeper=_Gatekeeper(),  # type: ignore[arg-type]
        executor=_Executor(),  # type: ignore[arg-type]
        semantic=spy,
        session_id="d62-player",
    )
    action_validation = await runner.validate_player_action(
        agent_id="kael",
        tick_id=0,
        action=WaitAction(type="WAIT", duration_ticks=1, rationale="czekam"),
        decision_id=uuid4(),
        context_id=uuid4(),
    )
    assert action_validation.decision is not None
    assert action_validation.code is None

    dialogue_validation = await runner.validate_player_dialogue(
        agent_id="kael",
        tick_id=0,
        player_id="alice",
        target_agent_id="barris",
        message="Cześć, Barris.",
        decision_id=uuid4(),
        context_id=uuid4(),
    )
    assert dialogue_validation.decision is not None
    assert dialogue_validation.code is None
    assert spy.expected_versions == [9, 9]


# -- D62-D5: one dialogue alias path ------------------------------------------


@pytest.mark.asyncio
async def test_action_level_utterance_alias_still_parses_as_speak_to_dialogue() -> None:
    payload = json.dumps(
        {
            "action": {
                "type": "SPEAK_TO",
                "target_agent_id": "a:barris",
                "utterance": "Oddaj dług.",
                "rationale": "mówię",
            },
            "rationale": "mówię",
        },
        ensure_ascii=False,
    )
    runner, _repo, _inference, gatekeeper = _turn_runner(inference_content=payload, graph_version=1)
    result = await runner.run("kael", 0)

    assert result.report.attempts == 1
    assert result.report.degraded is False
    assert result.decision is not None
    assert result.decision.action.type == "SPEAK_TO"
    assert result.decision.action.dialogue == "Oddaj dług."
    assert result.report.aliased_key_histogram == {"action.utterance->dialogue": 1}
    assert len(gatekeeper.calls) == 1


def test_flat_provider_speak_to_keeps_intent_fallback_but_drops_utterance_path() -> None:
    flat_intent = {
        "type": "SPEAK",
        "action": "SPEAK",
        "target": "a:barris",
        "intent": "Oddaj dług.",
        "rationale": "mówię",
    }
    coerced_intent = TurnRunner._coerce_action_shape(flat_intent)
    assert coerced_intent["action"]["type"] == "SPEAK_TO"
    assert coerced_intent["action"]["dialogue"] == "Oddaj dług."

    # D62-D5: the flat provider shape no longer has a duplicate ``utterance`` fallback; the
    # action-level alias list (normalise_action_envelope) is the single utterance path.
    flat_utterance = {
        "type": "SPEAK",
        "action": "SPEAK",
        "target": "a:barris",
        "utterance": "Oddaj dług.",
        "rationale": "mówię",
    }
    coerced_utterance = TurnRunner._coerce_action_shape(flat_utterance)
    assert coerced_utterance["action"]["type"] == "SPEAK_TO"
    assert "dialogue" not in coerced_utterance["action"]
