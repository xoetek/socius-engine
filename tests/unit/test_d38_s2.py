"""D38-T1/T2/T3: System 2 dispatch by kind, relationship deltas and typed refusals."""

from __future__ import annotations

import json
from typing import Any
from uuid import uuid4

import pytest

from socius_engine.domain import (
    ErrorCode,
    System2Proposal,
    TurnRejected,
    ValidatedAction,
    WriteOutcome,
)
from socius_engine.graph.snapshot import GraphContext, GraphNode
from socius_engine.inference import MockInference
from socius_engine.orchestrator.gatekeeper import (
    S2_LEASE_OWNER,
    S2_TURN_NAMESPACE,
    TurnResult,
)
from socius_engine.orchestrator.synthesizer import MemorySynthesizer, validated_actions_for


def _ctx(*, include_barris: bool = True) -> GraphContext:
    nodes = [
        GraphNode(key="kael", label="Agent", props={"name": "Kael", "visibility": "PUBLIC"}),
        GraphNode(
            key="f_1",
            label="Fact",
            props={
                "subject_key": "kael",
                "predicate": "LUBI",
                "object_literal": "x",
                "visibility": "PUBLIC",
            },
        ),
    ]
    if include_barris:
        nodes.append(
            GraphNode(key="barris", label="Agent", props={"name": "Barris", "visibility": "PUBLIC"})
        )
    return GraphContext(
        root_key="kael",
        tick=1,
        depth=2,
        graph_version=1,
        nodes=tuple(nodes),
        edges=(),
        lock_tokens={},
    )


def _proposal(
    kind: str,
    *,
    scope: str = "AGENT",
    agent_id: str | None = None,
    payload: dict[str, Any] | None = None,
    summary: str = "x",
) -> System2Proposal:
    return System2Proposal(
        proposal_id=uuid4(),
        session_id="s",
        produced_at_tick=0,
        model_id="narrator",
        kind=kind,  # type: ignore[arg-type]
        scope=scope,  # type: ignore[arg-type]
        agent_id=agent_id,
        confidence=0.5,
        summary=summary,
        payload=payload or {},
    )


def _delta_payload(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "target_key": "barris",
        "trust_delta": 0.2,
        "affinity_delta": -0.1,
        "reason": "shared meal",
    }
    payload.update(overrides)
    return payload


# --------------------------------------------------------------------------- T1 dispatch


def test_reflection_action_is_byte_identical() -> None:
    proposal = _proposal("REFLECTION", summary="Kael rozważa spłatę długu.")
    actions = validated_actions_for(proposal, ctx=_ctx(), agent_key="kael")
    assert actions == (
        ValidatedAction(kind="reflect", params={"summary": "Kael rozważa spłatę długu."}),
    )


def test_relationship_delta_maps_to_change_relation_not_reflect() -> None:
    proposal = _proposal("RELATIONSHIP_DELTA", payload=_delta_payload())
    actions = validated_actions_for(proposal, ctx=_ctx(), agent_key="kael")
    assert len(actions) == 1
    action = actions[0]
    assert action.kind == "change_relation"
    assert action.kind != "reflect"
    assert action.params == {
        "target_key": "barris",
        "trust_delta": 0.2,
        "affinity_delta": -0.1,
        "reason": "shared meal",
    }


def test_relationship_delta_converts_integer_deltas_to_float() -> None:
    proposal = _proposal(
        "RELATIONSHIP_DELTA",
        payload=_delta_payload(trust_delta=1, affinity_delta=0),
    )
    actions = validated_actions_for(proposal, ctx=_ctx(), agent_key="kael")
    params = actions[0].params
    assert isinstance(params["trust_delta"], float) and params["trust_delta"] == 1.0
    assert isinstance(params["affinity_delta"], float) and params["affinity_delta"] == 0.0


def test_global_event_is_refused_typed() -> None:
    with pytest.raises(TurnRejected) as exc:
        validated_actions_for(_proposal("GLOBAL_EVENT"), ctx=_ctx(), agent_key="kael")
    assert exc.value.code is ErrorCode.E_UNSUPPORTED_KIND


def test_truth_fact_is_refused_typed() -> None:
    with pytest.raises(TurnRejected) as exc:
        validated_actions_for(_proposal("TRUTH_FACT"), ctx=_ctx(), agent_key="kael")
    assert exc.value.code is ErrorCode.E_TRUTH_FACT_FORBIDDEN


def test_world_scope_is_refused_typed() -> None:
    proposal = _proposal("REFLECTION", scope="WORLD")
    with pytest.raises(TurnRejected) as exc:
        validated_actions_for(proposal, ctx=_ctx(), agent_key="kael")
    assert exc.value.code is ErrorCode.E_UNSUPPORTED_KIND


def test_mismatched_agent_id_is_refused_typed() -> None:
    proposal = _proposal("REFLECTION", agent_id="barris")
    with pytest.raises(TurnRejected) as exc:
        validated_actions_for(proposal, ctx=_ctx(), agent_key="kael")
    assert exc.value.code is ErrorCode.E_REF_UNKNOWN_AGENT


@pytest.mark.parametrize("agent_id", [None, "kael"])
def test_unset_or_equal_agent_id_is_accepted(agent_id: str | None) -> None:
    proposal = _proposal("REFLECTION", agent_id=agent_id, summary="ok")
    actions = validated_actions_for(proposal, ctx=_ctx(), agent_key="kael")
    assert actions == (ValidatedAction(kind="reflect", params={"summary": "ok"}),)


# --------------------------------------------------------------------------- T2 payload guards


@pytest.mark.parametrize("field", ["target_key", "trust_delta", "affinity_delta", "reason"])
def test_missing_payload_field_is_refused(field: str) -> None:
    payload = _delta_payload()
    del payload[field]
    with pytest.raises(TurnRejected) as exc:
        validated_actions_for(
            _proposal("RELATIONSHIP_DELTA", payload=payload), ctx=_ctx(), agent_key="kael"
        )
    assert exc.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD


@pytest.mark.parametrize("field", ["target_key", "trust_delta", "affinity_delta", "reason"])
def test_none_payload_field_is_refused_as_missing(field: str) -> None:
    payload = _delta_payload(**{field: None})
    with pytest.raises(TurnRejected) as exc:
        validated_actions_for(
            _proposal("RELATIONSHIP_DELTA", payload=payload), ctx=_ctx(), agent_key="kael"
        )
    assert exc.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD


@pytest.mark.parametrize("field", ["trust_delta", "affinity_delta"])
@pytest.mark.parametrize(
    "bad",
    [
        "0.1",
        True,
        False,
        [0.1],
        {"v": 0.1},
        float("nan"),
        float("inf"),
        float("-inf"),
        1.5,
        -1.5,
    ],
)
def test_invalid_delta_is_refused_typed(field: str, bad: Any) -> None:
    payload = _delta_payload(**{field: bad})
    with pytest.raises(TurnRejected) as exc:
        validated_actions_for(
            _proposal("RELATIONSHIP_DELTA", payload=payload), ctx=_ctx(), agent_key="kael"
        )
    assert exc.value.code is ErrorCode.E_SCHEMA_TYPE


@pytest.mark.parametrize("bound", [-1, 1, -1.0, 1.0])
def test_inclusive_delta_bounds_are_accepted(bound: float) -> None:
    payload = _delta_payload(trust_delta=bound, affinity_delta=bound)
    actions = validated_actions_for(
        _proposal("RELATIONSHIP_DELTA", payload=payload), ctx=_ctx(), agent_key="kael"
    )
    assert actions[0].params["trust_delta"] == float(bound)
    assert actions[0].params["affinity_delta"] == float(bound)


@pytest.mark.parametrize("bad_reason", [123, ["why"], {"why": 1}, "x" * 401])
def test_invalid_reason_is_refused_typed(bad_reason: Any) -> None:
    payload = _delta_payload(reason=bad_reason)
    with pytest.raises(TurnRejected) as exc:
        validated_actions_for(
            _proposal("RELATIONSHIP_DELTA", payload=payload), ctx=_ctx(), agent_key="kael"
        )
    assert exc.value.code is ErrorCode.E_SCHEMA_TYPE


@pytest.mark.parametrize("reason", ["", "x" * 400])
def test_reason_empty_and_max_length_are_accepted(reason: str) -> None:
    payload = _delta_payload(reason=reason)
    actions = validated_actions_for(
        _proposal("RELATIONSHIP_DELTA", payload=payload), ctx=_ctx(), agent_key="kael"
    )
    assert actions[0].params["reason"] == reason


@pytest.mark.parametrize("bad_target", ["", 123, ["barris"], True])
def test_invalid_target_type_is_refused_typed(bad_target: Any) -> None:
    payload = _delta_payload(target_key=bad_target)
    with pytest.raises(TurnRejected) as exc:
        validated_actions_for(
            _proposal("RELATIONSHIP_DELTA", payload=payload), ctx=_ctx(), agent_key="kael"
        )
    assert exc.value.code is ErrorCode.E_SCHEMA_TYPE


def test_unknown_target_is_refused_typed() -> None:
    payload = _delta_payload(target_key="ghost")
    with pytest.raises(TurnRejected) as exc:
        validated_actions_for(
            _proposal("RELATIONSHIP_DELTA", payload=payload), ctx=_ctx(), agent_key="kael"
        )
    assert exc.value.code is ErrorCode.E_REF_UNKNOWN_AGENT


def test_out_of_slice_target_is_refused_typed() -> None:
    payload = _delta_payload(target_key="barris")
    with pytest.raises(TurnRejected) as exc:
        validated_actions_for(
            _proposal("RELATIONSHIP_DELTA", payload=payload),
            ctx=_ctx(include_barris=False),
            agent_key="kael",
        )
    assert exc.value.code is ErrorCode.E_REF_UNKNOWN_AGENT


def test_non_agent_target_is_refused_typed() -> None:
    payload = _delta_payload(target_key="f_1")
    with pytest.raises(TurnRejected) as exc:
        validated_actions_for(
            _proposal("RELATIONSHIP_DELTA", payload=payload), ctx=_ctx(), agent_key="kael"
        )
    assert exc.value.code is ErrorCode.E_REF_UNKNOWN_AGENT


def test_self_target_is_refused_typed() -> None:
    payload = _delta_payload(target_key="kael")
    with pytest.raises(TurnRejected) as exc:
        validated_actions_for(
            _proposal("RELATIONSHIP_DELTA", payload=payload), ctx=_ctx(), agent_key="kael"
        )
    assert exc.value.code is ErrorCode.E_SELF_TARGET


def test_missing_context_treats_target_as_unknown() -> None:
    with pytest.raises(TurnRejected) as exc:
        validated_actions_for(
            _proposal("RELATIONSHIP_DELTA", payload=_delta_payload()),
            ctx=None,
            agent_key="kael",
        )
    assert exc.value.code is ErrorCode.E_REF_UNKNOWN_AGENT


# --------------------------------------------------------------------------- run accounting


class _Repo:
    async def ego_subgraph(self, *a: Any, **k: Any) -> GraphContext:
        return _ctx()

    async def open_tasks(self, *a: Any, **k: Any) -> list[dict[str, Any]]:
        return []


class _NoCommitGatekeeper:
    def __init__(self) -> None:
        self.calls = 0

    async def commit_turn(self, ctx: Any, decision: Any, **kw: Any) -> Any:
        self.calls += 1
        raise AssertionError("must not commit")


class _RejectingGatekeeper:
    def __init__(self) -> None:
        self.calls = 0

    async def commit_turn(self, ctx: Any, decision: Any, **kw: Any) -> Any:
        self.calls += 1
        raise TurnRejected(ErrorCode.E_SELF_TARGET)


class _RecordingGatekeeper:
    def __init__(self, *, replayed: bool = False) -> None:
        self.replayed = replayed
        self.calls = 0
        self.kwargs: list[dict[str, Any]] = []

    async def commit_turn(self, ctx: Any, decision: Any, **kw: Any) -> TurnResult:
        self.calls += 1
        self.kwargs.append(kw)
        return TurnResult(
            outcome=WriteOutcome(
                turn_id="s2-turn",
                replayed=self.replayed,
                graph_version_after=2,
                events_created=0 if self.replayed else 1,
            ),
            attempts=1,
        )


def _synth(gatekeeper: Any, responses: list[str], *, every_n_ticks: int = 1) -> MemorySynthesizer:
    return MemorySynthesizer(
        repository=_Repo(),  # type: ignore[arg-type]
        gatekeeper=gatekeeper,
        inference=MockInference(responses),
        session_id="s",
        every_n_ticks=every_n_ticks,
    )


@pytest.mark.parametrize(
    ("raw", "code"),
    [
        ({"kind": "TASK_CREATION", "summary": "zadanie"}, "E_SCHEMA_MISSING_FIELD"),
        ({"kind": "GLOBAL_EVENT", "summary": "event"}, "E_UNSUPPORTED_KIND"),
        ({"kind": "REFLECTION", "summary": "x", "scope": "WORLD"}, "E_UNSUPPORTED_KIND"),
        (
            {"kind": "REFLECTION", "summary": "x", "scope": "AGENT", "agent_id": "barris"},
            "E_REF_UNKNOWN_AGENT",
        ),
        (
            {
                "kind": "RELATIONSHIP_DELTA",
                "summary": "rel",
                "payload": _delta_payload(target_key="ghost"),
            },
            "E_REF_UNKNOWN_AGENT",
        ),
    ],
)
async def test_run_refusal_writes_nothing_and_counts(raw: dict[str, Any], code: str) -> None:
    gate = _NoCommitGatekeeper()
    synth = _synth(gate, [json.dumps(raw)])
    result = await synth.run(1, agent_key="kael")
    assert result is None
    assert gate.calls == 0
    assert synth.rejected == [code]
    assert synth.rejection_reasons == {code: 1}
    assert synth.committed == []
    assert synth.last_committed is None
    assert synth.replayed == 0


async def test_gatekeeper_turn_rejected_records_typed_code() -> None:
    gate = _RejectingGatekeeper()
    synth = _synth(gate, [json.dumps({"kind": "REFLECTION", "summary": "x"})])
    staged = await synth.run(1, agent_key="kael")
    assert staged is not None
    assert gate.calls == 0  # D47-T2: run only stages; the barrier commit happens separately
    result = await synth.commit_staged()
    assert result is None
    assert gate.calls == 1
    assert synth.rejected == ["E_SELF_TARGET"]
    assert synth.rejection_reasons == {"E_SELF_TARGET": 1}
    assert synth.committed == []
    assert synth.last_committed is None


async def test_valid_relationship_delta_commits_change_relation() -> None:
    raw = {
        "kind": "RELATIONSHIP_DELTA",
        "scope": "AGENT",
        "summary": "Relacja Kaela i Barrisa się poprawia.",
        "payload": _delta_payload(),
    }
    gate = _RecordingGatekeeper()
    synth = _synth(gate, [json.dumps(raw)])
    staged = await synth.run(1, agent_key="kael")
    assert staged is not None and staged.status == "VALIDATED"
    assert gate.calls == 0  # staged only; no write before the tick barrier
    proposal = await synth.commit_staged()

    assert proposal is not None and proposal.status == "VALIDATED"
    assert gate.calls == 1
    call = gate.kwargs[0]
    assert call["strict_graph_version"] is False
    assert call["turn_namespace"] == S2_TURN_NAMESPACE
    assert call["lease_owner"] == S2_LEASE_OWNER
    actions = call["actions"]
    assert len(actions) == 1
    assert actions[0].kind == "change_relation"
    assert actions[0].params == {
        "target_key": "barris",
        "trust_delta": 0.2,
        "affinity_delta": -0.1,
        "reason": "shared meal",
    }
    assert len(synth.committed) == 1
    assert synth.last_committed is not None
    assert "kind=RELATIONSHIP_DELTA" in synth.last_committed
    assert synth.rejected == []


async def test_replayed_relationship_delta_is_not_counted_committed() -> None:
    raw = {
        "kind": "RELATIONSHIP_DELTA",
        "scope": "AGENT",
        "summary": "Relacja Kaela i Barrisa się poprawia.",
        "payload": _delta_payload(),
    }
    gate = _RecordingGatekeeper(replayed=True)
    synth = _synth(gate, [json.dumps(raw)])
    staged = await synth.run(1, agent_key="kael")
    assert staged is not None
    assert gate.calls == 0
    result = await synth.commit_staged()

    assert result is None
    assert gate.calls == 1
    assert synth.committed == []
    assert synth.last_committed is None
    assert synth.replayed == 1
    assert synth.rejected == []
    assert gate.kwargs[0]["actions"][0].kind == "change_relation"


async def test_tick_report_counts_refusal_and_never_claims_it_committed(tmp_path: Any) -> None:
    """A refused S2 proposal is counted, writes nothing and is never reported as committed."""
    from socius_engine.orchestrator import EventQueue, TickEngine
    from socius_engine.simulation import NullAdapter
    from socius_engine.telemetry import TraceWriter

    synth = _synth(
        _NoCommitGatekeeper(),
        [json.dumps({"kind": "TASK_CREATION", "summary": "zadanie", "scope": "AGENT"})],
    )
    assert await synth.run(1, agent_key="kael") is None
    synth.maybe_spawn = lambda tick, *, agent_key: None  # type: ignore[method-assign]

    trace = TraceWriter(tmp_path / "d38-refusal.jsonl")
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=trace,
        session_seed=42,
        agents=["kael"],
        session_id="s",
        synthesizer=synth,
    )
    try:
        report = await engine.run_tick(0)
    finally:
        trace.close()

    assert report.system2_rejected == 1
    assert report.system2_rejection_reasons == {"E_SCHEMA_MISSING_FIELD": 1}
    assert report.system2_committed == 0
    assert report.system2_last_committed is None
