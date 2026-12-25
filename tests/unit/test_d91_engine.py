"""D91 engine/orchestrator tests: S2 rotation, reflection bound, trust semantics, activation.

Pure unit tests (no DB, no network, no provider): deterministic rotation over located agents,
the single 400-char reflection summary bound, the pinned KRAW/trust prompt clause, emergent
acquaintance relation notes, the E_DISTRUST deal gate and trusted-company activation feedback.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import pytest

from socius_engine.domain import (
    AgentDecision,
    ErrorCode,
    PayGold,
    SpeakTo,
    System2Proposal,
    TurnRejected,
    WriteOutcome,
    prompts_pl,
)
from socius_engine.domain.prompts_pl import (
    S2_CONTEXT_REFLECTION_RULE,
    S2_CONTRACT_HINT_TEMPLATE,
    S2_SUMMARY_MAX_CHARS,
    S2_SYSTEM_PROMPT,
    SYSTEM_PROMPT,
    bound_s2_summary,
    render_s2_contract_hint,
)
from socius_engine.domain.trust import TRUST_DEAL_FLOOR
from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode, LockToken
from socius_engine.inference import MockInference
from socius_engine.orchestrator import EventQueue, SemanticValidator, TickEngine
from socius_engine.orchestrator import activation as activation_module
from socius_engine.orchestrator.activation import (
    NEED_WEIGHT,
    ActivationScheduler,
    AgentSignals,
)
from socius_engine.orchestrator.gatekeeper import TurnResult, to_validated_actions
from socius_engine.orchestrator.synthesizer import (
    S2_CONTRACT_HINT,
    MemorySynthesizer,
    validated_actions_for,
)
from socius_engine.orchestrator.turn import TurnRunner
from socius_engine.simulation import NullAdapter
from socius_engine.telemetry import TraceWriter

CONTEXT_ID = UUID("00000000-0000-4000-8000-000000000002")
DECISION_ID = UUID("00000000-0000-4000-8000-000000000001")


# -- shared fixtures ------------------------------------------------------------


def _ctx(
    *,
    knows_trust: float | None = None,
    knows_valid_to: int | None = None,
) -> GraphContext:
    edges: list[GraphEdge] = [
        GraphEdge(type="LOCATED_IN", source="kael", target="karczma", props={}),
        GraphEdge(type="LOCATED_IN", source="barris", target="karczma", props={}),
        GraphEdge(type="LOCATED_IN", source="marta", target="rynek", props={}),
    ]
    if knows_trust is not None or knows_valid_to is not None:
        props: dict[str, Any] = {"trust": 0.0 if knows_trust is None else knows_trust}
        if knows_valid_to is not None:
            props["valid_to_tick"] = knows_valid_to
        edges.append(GraphEdge(type="KNOWS", source="kael", target="barris", props=props))
    return GraphContext(
        root_key="kael",
        tick=0,
        graph_version=1,
        nodes=(
            GraphNode(key="kael", label="Agent", props={"gold": 14, "visibility": "PUBLIC"}),
            GraphNode(key="barris", label="Agent", props={"gold": 3, "visibility": "PUBLIC"}),
            GraphNode(key="marta", label="Agent", props={"gold": 9, "visibility": "PUBLIC"}),
            GraphNode(key="karczma", label="Location", props={"visibility": "PUBLIC"}),
            GraphNode(key="rynek", label="Location", props={"visibility": "PUBLIC"}),
        ),
        edges=tuple(edges),
        lock_tokens={"Agent:kael": LockToken(version=7, updated_tick=0)},
    )


def _decision(action: Any, *, agent: str = "kael") -> AgentDecision:
    return AgentDecision(
        decision_id=DECISION_ID,
        session_id="s",
        tick_id=0,
        agent_id=agent,
        context_id=CONTEXT_ID,
        action=action,
        rationale="d91",
    )


def _pay_decision(*, amount: int = 1, target: str = "a:barris") -> AgentDecision:
    return _decision(
        PayGold(type="PAY_GOLD", target_agent_id=target, amount=amount, rationale="płacę")
    )


def _reflection(summary: str) -> System2Proposal:
    return System2Proposal(
        proposal_id=uuid4(),
        session_id="d91",
        produced_at_tick=0,
        model_id="narrator",
        kind="REFLECTION",
        scope="AGENT",
        agent_id="kael",
        confidence=0.5,
        summary=summary,
    )


class _S2Repo:
    async def ego_subgraph(self, agent_key: str, tick: int, **kw: Any) -> GraphContext:
        return GraphContext(
            root_key=agent_key,
            tick=tick,
            depth=2,
            graph_version=3,
            nodes=(GraphNode(key=agent_key, label="Agent", props={"version": 1}),),
            edges=(),
            lock_tokens={f"Agent:{agent_key}": LockToken(version=1, updated_tick=0)},
        )

    async def open_tasks(self, *args: Any, **kwargs: Any) -> list[dict[str, Any]]:
        return []


class _RecordingS2Gatekeeper:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    async def commit_turn(
        self, ctx: GraphContext, decision: AgentDecision, **kwargs: Any
    ) -> TurnResult:
        self.calls.append({"ctx": ctx, "decision": decision, "kwargs": kwargs})
        return TurnResult(
            outcome=WriteOutcome(
                turn_id=f"s2:{decision.tick_id}:{decision.agent_id}",
                replayed=False,
                graph_version_after=1,
            ),
            attempts=1,
        )


def _s2_synth(responses: list[str], gate: Any) -> MemorySynthesizer:
    return MemorySynthesizer(
        repository=_S2Repo(),  # type: ignore[arg-type]
        gatekeeper=gate,
        inference=MockInference(responses),
        session_id="d91",
        every_n_ticks=1,
    )


_REFLECTION_RESPONSE = json.dumps(
    {"kind": "REFLECTION", "summary": "Krótka refleksja.", "scope": "AGENT"},
    ensure_ascii=False,
)


async def _spawn_and_commit(synth: MemorySynthesizer, tick: int, **kwargs: Any) -> None:
    task = synth.maybe_spawn(tick, **kwargs)
    assert task is not None
    await task
    assert await synth.commit_staged() is not None


# -- A: deterministic S2 rotation (D91-D2) -------------------------------------


async def test_s2_rotation_visits_distinct_sorted_agents_and_is_deterministic() -> None:
    async def sequence() -> list[str]:
        gate = _RecordingS2Gatekeeper()
        synth = _s2_synth([_REFLECTION_RESPONSE] * 6, gate)
        agents = ("marta", "kael", "barris")
        for tick in (1, 2, 3):
            await _spawn_and_commit(synth, tick, agents=agents, located=agents)
        return [call["decision"].agent_id for call in gate.calls]

    first = await sequence()
    second = await sequence()
    assert first == ["barris", "kael", "marta"]
    assert len(set(first)) == 3
    assert second == first


async def test_s2_rotation_skips_in_transit_and_falls_back_to_sorted_full_list() -> None:
    agents = ("marta", "kael", "barris")

    gate = _RecordingS2Gatekeeper()
    synth = _s2_synth([_REFLECTION_RESPONSE] * 4, gate)
    for tick in (1, 2):
        await _spawn_and_commit(synth, tick, agents=agents, located=("marta", "kael"))
    assert [call["decision"].agent_id for call in gate.calls] == ["kael", "marta"]

    gate_all = _RecordingS2Gatekeeper()
    synth_all = _s2_synth([_REFLECTION_RESPONSE] * 4, gate_all)
    for tick in (1, 2, 3):
        await _spawn_and_commit(synth_all, tick, agents=agents, located=())
    assert [call["decision"].agent_id for call in gate_all.calls] == ["barris", "kael", "marta"]


async def test_s2_rotation_advances_past_last_key_when_located_set_changes() -> None:
    gate = _RecordingS2Gatekeeper()
    synth = _s2_synth([_REFLECTION_RESPONSE] * 4, gate)
    agents = ("marta", "kael", "barris")
    # barris picked first; next tick barris is not located -> next sorted key after barris.
    await _spawn_and_commit(synth, 1, agents=agents, located=agents)
    await _spawn_and_commit(synth, 2, agents=agents, located=("marta", "kael"))
    # kael picked second; ticking again with kael absent advances to the next sorted key.
    await _spawn_and_commit(synth, 3, agents=agents, located=("barris", "marta"))
    assert [call["decision"].agent_id for call in gate.calls] == ["barris", "kael", "marta"]


async def test_s2_rotation_resets_for_replay() -> None:
    gate = _RecordingS2Gatekeeper()
    synth = _s2_synth([_REFLECTION_RESPONSE] * 5, gate)
    agents = ("marta", "kael", "barris")
    for tick in (1, 2):
        await _spawn_and_commit(synth, tick, agents=agents, located=None)
    first_sequence = [call["decision"].agent_id for call in gate.calls]
    assert first_sequence == ["barris", "kael"]

    synth.reset_for_replay()
    await _spawn_and_commit(synth, 1, agents=agents, located=None)
    assert gate.calls[-1]["decision"].agent_id == first_sequence[0] == "barris"


async def test_tick_engine_passes_located_pool_from_signals(tmp_path: Path) -> None:
    class _FakeS2:
        def __init__(self) -> None:
            self.spawns: list[tuple[int, tuple[str, ...], list[str] | None]] = []
            self.calls = 0
            self.skipped = 0
            self.barrier_skipped = 0
            self.committed: list[object] = []
            self.replayed = 0
            self.rejected: list[str] = []
            self.errors: list[str] = []
            self.rejection_reasons: dict[str, int] = {}
            self.last_error: str | None = None
            self.last_rejection: object | None = None
            self.last_committed: str | None = None

        async def commit_staged(self) -> None:
            return None

        def maybe_spawn(
            self,
            tick: int,
            *,
            agents: Sequence[str] = (),
            located: Sequence[str] | None = None,
            agent_key: str | None = None,
        ) -> None:
            self.spawns.append((tick, tuple(agents), None if located is None else list(located)))

    class _SignalsRepo:
        def __init__(self, rows: list[dict[str, Any]], *, fail: bool = False) -> None:
            self.rows = rows
            self.fail = fail

        async def activation_signals(self, tick: int) -> list[dict[str, Any]]:
            if self.fail:
                raise RuntimeError("signal read error")
            return self.rows

        async def world_state(self) -> dict[str, Any]:
            return {"tick": 0, "graph_version": 0}

        async def due_arrivals(self, tick: int) -> list[dict[str, Any]]:
            return []

    agents = ["marta", "kael", "barris"]
    rows = [
        {"agent": "kael", "in_transit": False},
        {"agent": "barris", "in_transit": True},
        {"agent": "marta", "in_transit": False},
    ]
    synth = _FakeS2()
    trace = TraceWriter(tmp_path / "tick-signals.jsonl")
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=trace,
        session_seed=42,
        agents=agents,
        repository=_SignalsRepo(rows),  # type: ignore[arg-type]
        synthesizer=synth,  # type: ignore[arg-type]
        session_id="d91:signals",
        enable_planner=False,
    )
    try:
        await engine.run_tick(1)
    finally:
        trace.close()
    assert synth.spawns == [(1, tuple(agents), ["kael", "marta"])]

    failed_synth = _FakeS2()
    failed_trace = TraceWriter(tmp_path / "tick-signals-fail.jsonl")
    failed_engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=failed_trace,
        session_seed=42,
        agents=agents,
        repository=_SignalsRepo(rows, fail=True),  # type: ignore[arg-type]
        synthesizer=failed_synth,  # type: ignore[arg-type]
        session_id="d91:signals-fail",
        enable_planner=False,
    )
    try:
        await failed_engine.run_tick(1)
    finally:
        failed_trace.close()
    assert failed_synth.spawns == [(1, tuple(agents), None)]


# -- B: single 400-char reflection summary bound (D91-D3) ----------------------


def test_s2_summary_bound_constant_prompt_and_hint() -> None:
    assert S2_SUMMARY_MAX_CHARS == 400
    assert prompts_pl.__all__.count("S2_SUMMARY_MAX_CHARS") == 1
    assert prompts_pl.__all__.count("bound_s2_summary") == 1
    assert "summary" in S2_SYSTEM_PROMPT and "400" in S2_SYSTEM_PROMPT
    assert "<=400" in S2_CONTRACT_HINT
    assert "400" in S2_CONTRACT_HINT_TEMPLATE
    assert "<=400" in S2_CONTEXT_REFLECTION_RULE
    assert "400" in render_s2_contract_hint(20)


def test_bound_s2_summary_cuts_once_with_explicit_ellipsis_or_keeps_verbatim() -> None:
    below = "a" * 399
    at_bound = "b" * 400
    assert bound_s2_summary(below) == below
    assert bound_s2_summary(at_bound) == at_bound

    cut = bound_s2_summary("x" * 900)
    assert len(cut) == 400
    assert cut.endswith("…")
    assert cut == "x" * 399 + "…"

    spaced = bound_s2_summary("a" * 398 + "   " + "b" * 500)
    assert len(spaced) <= 400
    assert spaced.endswith("…")
    assert spaced == "a" * 398 + "…"


def test_reflection_validation_uses_the_single_bound() -> None:
    long_summary = "S" * 900
    actions = validated_actions_for(_reflection(long_summary), ctx=_ctx(), agent_key="kael")
    assert actions[0].kind == "reflect"
    stored = actions[0].params["summary"]
    assert len(stored) <= S2_SUMMARY_MAX_CHARS
    assert stored.endswith("…")
    assert stored == bound_s2_summary(long_summary)

    short = "Krótkie podsumowanie."
    short_actions = validated_actions_for(_reflection(short), ctx=_ctx(), agent_key="kael")
    assert short_actions[0].params["summary"] == short


async def test_reflection_commit_observability_matches_stored_event_summary() -> None:
    long_summary = "Z" * 900
    gate = _RecordingS2Gatekeeper()
    synth = _s2_synth(
        [json.dumps({"kind": "REFLECTION", "summary": long_summary, "scope": "AGENT"})],
        gate,
    )
    assert await synth.run(1, agent_key="kael") is not None
    assert await synth.commit_staged() is not None
    assert len(gate.calls) == 1
    actions = gate.calls[0]["kwargs"]["actions"]
    assert [action.kind for action in actions] == ["reflect"]
    stored = actions[0].params["summary"]
    assert len(stored) <= S2_SUMMARY_MAX_CHARS
    assert stored.endswith("…")
    assert gate.calls[0]["decision"].action.rationale == stored
    assert synth.last_committed is not None
    assert synth.last_committed.endswith(f" summary={stored}")


async def test_short_reflection_summary_is_stored_verbatim() -> None:
    short = "Krótka refleksja bez przycinania."
    gate = _RecordingS2Gatekeeper()
    synth = _s2_synth(
        [json.dumps({"kind": "REFLECTION", "summary": short, "scope": "AGENT"})],
        gate,
    )
    assert await synth.run(1, agent_key="kael") is not None
    assert await synth.commit_staged() is not None
    actions = gate.calls[0]["kwargs"]["actions"]
    assert actions[0].params["summary"] == short
    assert synth.last_committed is not None
    assert synth.last_committed.endswith(f" summary={short}")


# -- C: pinned S1 prompt clause (D91-D5.1) -------------------------------------


def test_system_prompt_explains_kraw_knows_trust_fields() -> None:
    assert "KRAW" in SYSTEM_PROMPT
    assert "KNOWS" in SYSTEM_PROMPT
    assert "trust" in SYSTEM_PROMPT
    assert "aff" in SYSTEM_PROMPT
    assert "zaufaniem" in SYSTEM_PROMPT
    for token in ("OPEN", "READ", "DESTROY"):
        assert token not in SYSTEM_PROMPT


# -- D: emergent acquaintance mapping (D91-D5.2) -------------------------------


@pytest.mark.parametrize(
    ("tone", "expected"),
    [
        ("neutral", (0.05, 0.05)),
        ("warm", (0.10, 0.10)),
        ("cold", (-0.05, -0.05)),
        ("hostile", (-0.15, -0.15)),
        ("pleading", (0.02, 0.05)),
    ],
)
def test_speak_to_co_located_appends_relation_note_in_same_tuple(
    tone: Any, expected: tuple[float, float]
) -> None:
    decision = _decision(
        SpeakTo(
            type="SPEAK_TO",
            target_agent_id="a:barris",
            dialogue="Cześć.",
            tone=tone,
            rationale="witam",
        )
    )
    actions = to_validated_actions(decision, ctx=_ctx())
    assert [action.kind for action in actions] == ["speak", "relation_note"]
    assert isinstance(actions, tuple)
    assert actions[1].params == {
        "target_key": "barris",
        "trust_delta": expected[0],
        "affinity_delta": expected[1],
        "reason": f"speak:{tone}",
    }
    assert to_validated_actions(decision, ctx=_ctx()) == actions


def test_speak_to_non_colocated_skips_relation_note_but_ctxless_mapping_emits_it() -> None:
    decision = _decision(
        SpeakTo(
            type="SPEAK_TO",
            target_agent_id="a:marta",
            dialogue="Hej.",
            tone="warm",
            rationale="witam",
        )
    )
    assert [a.kind for a in to_validated_actions(decision, ctx=_ctx())] == ["speak"]
    assert [a.kind for a in to_validated_actions(decision, ctx=None)] == [
        "speak",
        "relation_note",
    ]


def test_pay_gold_appends_relation_note_in_same_tuple() -> None:
    decision = _pay_decision(amount=5)
    actions = to_validated_actions(decision, ctx=_ctx())
    assert [action.kind for action in actions] == ["transfer_gold", "relation_note"]
    assert isinstance(actions, tuple)
    assert actions[1].params == {
        "target_key": "barris",
        "trust_delta": 0.10,
        "affinity_delta": 0.05,
        "reason": "pay_gold",
    }
    assert to_validated_actions(decision, ctx=_ctx()) == actions


# -- E: E_DISTRUST hard gate (D91-D5.3) ----------------------------------------


def test_semantic_validator_refuses_pay_gold_to_distrusted_target() -> None:
    ctx = _ctx(knows_trust=-0.2)
    result = SemanticValidator().validate(_pay_decision(), ctx, agent_id="kael")
    assert result.ok is False
    report = result.report
    assert report is not None
    assert report.code is ErrorCode.E_DISTRUST
    assert report.retryable is True
    assert report.json_pointer == "/action/target_agent_id"
    # The refusal is pre-write: the actor snapshot version is untouched.
    assert ctx.lock_tokens["Agent:kael"].version == 7


@pytest.mark.parametrize(
    ("knows_trust", "knows_valid_to"),
    [(None, None), (0.0, None), (0.4, None), (-0.2, 5)],
)
def test_semantic_validator_allows_absent_zero_positive_or_closed_knows_edge(
    knows_trust: float | None, knows_valid_to: int | None
) -> None:
    ctx = _ctx(knows_trust=knows_trust, knows_valid_to=knows_valid_to)
    result = SemanticValidator().validate(_pay_decision(), ctx, agent_id="kael")
    assert result.ok is True, result.report


async def test_turn_runner_distrust_refusal_writes_nothing_and_keeps_actor_version() -> None:
    class _EmptyRepo:
        async def open_tasks(self, *args: Any, **kwargs: Any) -> list[Any]:
            return []

        async def recent_events(self, *args: Any, **kwargs: Any) -> list[Any]:
            return []

    class _StaticRetriever:
        def __init__(self, ctx: GraphContext) -> None:
            self.repository = _EmptyRepo()
            self._ctx = ctx

        async def retrieve(self, *args: Any, **kwargs: Any) -> GraphContext:
            return self._ctx

    class _NoWriteGatekeeper:
        def __init__(self) -> None:
            self.calls = 0

        async def commit_turn(self, *args: Any, **kwargs: Any) -> Any:
            self.calls += 1
            raise AssertionError("E_DISTRUST must refuse before any write")

    class _NoDispatch:
        def to_command(self, *args: Any, **kwargs: Any) -> Any:
            raise AssertionError("E_DISTRUST must never dispatch")

    raw = json.dumps(
        {
            "schema_version": "1.0",
            "decision_id": str(DECISION_ID),
            "session_id": "s",
            "tick_id": 0,
            "agent_id": "kael",
            "context_id": str(CONTEXT_ID),
            "action": {
                "type": "PAY_GOLD",
                "target_agent_id": "a:barris",
                "amount": 1,
                "rationale": "płacę",
            },
            "rationale": "płacę",
        },
        ensure_ascii=False,
    )
    ctx = _ctx(knows_trust=-0.2)
    gate = _NoWriteGatekeeper()
    runner = TurnRunner(
        retriever=_StaticRetriever(ctx),  # type: ignore[arg-type]
        inference=MockInference([raw, raw, raw]),
        gatekeeper=gate,  # type: ignore[arg-type]
        executor=_NoDispatch(),  # type: ignore[arg-type]
        session_id="s",
    )
    result = await runner.run("kael", 0)
    assert result.decision is None
    assert result.report.degraded is True
    assert gate.calls == 0
    codes = [r.error_code for r in result.report.rejected_attempts]
    assert codes == [ErrorCode.E_DISTRUST.value] * 3
    assert ctx.lock_tokens["Agent:kael"].version == 7


def test_gatekeeper_backstop_refuses_pay_gold_to_distrusted_target() -> None:
    with pytest.raises(TurnRejected) as exc:
        to_validated_actions(_pay_decision(), ctx=_ctx(knows_trust=-0.2))
    assert exc.value.code is ErrorCode.E_DISTRUST
    assert TRUST_DEAL_FLOOR == 0.0


# -- F: trusted_company activation signal + social-need modulation (D91-D5.4) --


def test_trusted_company_changes_social_need_score_and_reason_deterministically() -> None:
    scheduler = ActivationScheduler()

    def scored(trusted_company: float) -> Any:
        sig = AgentSignals(
            last_think_tick=10,
            social=0.1,
            purpose=0.5,
            trusted_company=trusted_company,
        )
        return scheduler._score("a1", sig, False, 10)

    zero = scored(0.0)
    trusted = scored(0.8)
    hostile = scored(-0.8)

    # trusted_company=0.0 is byte-identical to the pre-D91 needs contribution and reason.
    assert zero.reason == "needs"
    assert zero.score == round(NEED_WEIGHT * (0.3 - 0.1) / 0.3, 6)
    assert trusted.reason == "needs+trusted"
    assert hostile.reason == "needs+distrusted"
    assert trusted.score > zero.score > hostile.score
    for result in (zero, trusted, hostile):
        assert result.score == round(result.score, 6)
    assert scored(0.8) == trusted
    assert scored(-0.8) == hostile


def test_trusted_company_factor_clamps_at_half_and_one_and_a_half() -> None:
    scheduler = ActivationScheduler()

    def scored(trusted_company: float) -> Any:
        sig = AgentSignals(
            last_think_tick=10,
            social=0.24,
            purpose=0.5,
            trusted_company=trusted_company,
        )
        return scheduler._score("a1", sig, False, 10)

    capped_high = scored(1.0)
    extreme_high = scored(10.0)
    assert extreme_high.score == capped_high.score
    assert extreme_high.reason == capped_high.reason == "needs+trusted"
    # social_pressure=0.2 * clamped factor 1.5 = 0.3
    assert capped_high.score == round(0.3, 6)

    capped_low = scored(-1.0)
    extreme_low = scored(-10.0)
    assert extreme_low.score == capped_low.score
    assert extreme_low.reason == capped_low.reason == "needs+distrusted"
    # social_pressure=0.2 * clamped factor 0.5 = 0.1
    assert capped_low.score == round(0.1, 6)


async def test_signals_parses_and_clamps_trusted_company(tmp_path: Path) -> None:
    class _RowsRepo:
        async def activation_signals(self, tick: int) -> list[dict[str, Any]]:
            return [
                {"agent": "kael", "trusted_company": 0.8},
                {"agent": "barris", "trusted_company": -2.5},
                {"agent": "marta", "trusted_company": 9.0},
                {"agent": "zielonka"},
            ]

    trace = TraceWriter(tmp_path / "signals.jsonl")
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=trace,
        session_seed=42,
        agents=[],
        repository=_RowsRepo(),  # type: ignore[arg-type]
        enable_planner=False,
    )
    try:
        signals = await engine._signals(0)
    finally:
        trace.close()
    assert signals is not None
    assert signals["kael"].trusted_company == 0.8
    assert signals["barris"].trusted_company == -1.0
    assert signals["marta"].trusted_company == 1.0
    assert signals["zielonka"].trusted_company == 0.0
    assert AgentSignals().trusted_company == 0.0
    assert "TRUST_SOCIAL_WEIGHT" in activation_module.__all__
    assert activation_module.TRUST_SOCIAL_WEIGHT == 0.5
