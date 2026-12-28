"""D64 schema round-trip tests for reports, diagnostics and decisions (D64-T4, D4).

Behaviour-neutral proofs that the D63 flat-diagnostics contract and the report/decision models
survive ``model_validate(model_dump())`` and ``model_validate_json(model_dump_json())``:
``TickReport`` (including the populated ``AgentTurnReport``/``TurnDiagnostics`` sub-model),
``AgentTurnReport`` itself and a rich ``AgentDecision`` (SPEAK_TO with dialogue, rationale and
memory proposals). Flat serialization keeps diagnostic keys at the top level, the flat
compatibility properties stay readable, and ``TickReport.deterministic_digest()`` is preserved
across both round-trips.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from uuid import UUID

from socius_engine.domain import (
    AdapterFailure,
    AgentDecision,
    AgentTurnReport,
    DispatchCommand,
    ExternalEventReceipt,
    ExternalEventRecord,
    IngressReason,
    MemoryProposal,
    MemoryProposalKind,
    PlayerReceipt,
    RejectedAttempt,
    RoutineRecord,
    SpeakTo,
    TickReport,
    TurnDiagnostics,
)
from socius_engine.domain.diagnostics import TURN_DIAGNOSTIC_FIELDS

_NOW = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)

_DIAGNOSTICS = TurnDiagnostics(
    attempted_action_type="SPEAK_TO",
    raw_intent={"verb": "mów", "target": "kael"},
    resolved_action={"type": "SPEAK_TO", "target_agent_id": "kael"},
    rejected_attempts=(
        RejectedAttempt(
            attempt=1,
            error_code="E_SCHEMA_TYPE",
            error_detail="guard=G3 node=graph_version expected=1 actual=2",
            payload_sha256="b" * 64,
            payload_bytes=123,
            payload_excerpt='{"action":',
            truncated=True,
            payload_source="normalised",
            finish_reason="length",
            guard="G3",
            node="graph_version",
            expected=1,
            actual=2,
            holder="kael",
        ),
    ),
    dropped_keys=2,
    dropped_key_histogram={"tone": 2},
    hoisted_keys=1,
    hoisted_key_histogram={"rationale": 1},
    repetitions_blocked=3,
    aliased_key_histogram={"action.target->target_agent_id": 1},
    inferred_type_histogram={"SPEAK_TO": 1},
    unwrapped_action_wrapper={"SPEAK_TO": 1},
    tone_unknown=1,
    dropped_proposals=1,
    dropped_proposal_reasons={"E_SCHEMA_TYPE": 1},
    transport_cause="TimeoutError: timeout",
    finish_reason="stop",
    conflict_retry=1,
    repair_applications={"empty_speak_to": 1},
    target_name_repairs=2,
    appended_speech={"e_d64:7:kael:speak:2": "Zapłacone, dziękuję."},
)


def _agent_turn_report(**overrides: object) -> AgentTurnReport:
    base: dict[str, object] = dict(
        agent_id="kael",
        decision_id=UUID("00000000-0000-4000-8000-000000000010"),
        attempts=2,
        degraded=True,
        fallback_reason="E_SCHEMA_TYPE",
        errors=("E_SCHEMA_TYPE",),
        ttft_ms=120,
        total_ms=340,
        context_tokens=512,
        action_type="SPEAK_TO",
        structured_mode="json_schema",
        prompt_hash="c" * 64,
        context_truncated=True,
        events_kept=4,
        events_dropped=1,
        inference_attempts=2,
        last_error="E_SCHEMA_TYPE",
        diagnostics=_DIAGNOSTICS,
    )
    base.update(overrides)
    return AgentTurnReport(**base)  # type: ignore[arg-type]


def _tick_report(**overrides: object) -> TickReport:
    base: dict[str, object] = dict(
        session_id="d64",
        tick_id=7,
        status="COMMIT",
        degraded=True,
        ticks_per_day=20,
        rng_seed=42,
        graph_version_before=3,
        graph_version_after=4,
        agents=(_agent_turn_report(),),
        stage_ms={"observe": 3, "activate": 2, "turns": 12, "commit": 4, "dispatch": 1},
        conflicts={"G3": 1},
        cognitive_active=2,
        deferred_turns=1,
        activation_ratio=0.5,
        batch_partial_failures=1,
        dispatch_failures=0,
        arrival_errors=1,
        external_events=(
            ExternalEventRecord(
                ordinal=0,
                event_id=UUID("00000000-0000-4000-8000-000000000020"),
                tick_id=7,
                occurred_at=_NOW,
                actor_id="kael",
                target_ids=("barris",),
                location_id="karczma",
                payload={"kind": "bell", "loud": True},
                payload_sha256="d" * 64,
                payload_bytes=17,
                truncated=False,
                client_id="cli",
                idempotency_key="idem-1",
            ),
        ),
        external_events_skipped=2,
        ingress_outcomes=(
            ExternalEventReceipt(
                status="duplicate",
                client_id="cli",
                idempotency_key="idem-1",
                reason=IngressReason.DUPLICATE_IDEMPOTENCY_KEY,
                event_id=UUID("00000000-0000-4000-8000-000000000021"),
                tick_id=7,
                queue_depth=0,
            ),
        ),
        ingress_outcomes_suppressed=1,
        player_outcomes=(
            PlayerReceipt(
                kind="dialogue",
                player_id="player-1",
                agent_id="kael",
                status="queued",
                queued=True,
                reason=None,
                detail="czekam na turę",
                target_tick=8,
                decision_id=UUID("00000000-0000-4000-8000-000000000022"),
                context_id=UUID("00000000-0000-4000-8000-000000000023"),
                turn_id="turn-1",
                event_key="evt-1",
            ),
        ),
        adapter_failures=(
            AdapterFailure(
                phase="drain_external_events",
                error_type="RuntimeError",
                reason="stub adapter failure",
                timeout=True,
            ),
        ),
        routine=(RoutineRecord(tick_id=7, agent_id="barris", routine_kind="rest"),),
        system2_calls=3,
        system2_committed=2,
        system2_rejected=1,
        system2_errors=0,
        system2_skipped=1,
        system2_replayed=1,
        system2_last_error="E_SCHEMA_TYPE",
        system2_rejection_reasons={"E_SCHEMA_TYPE": 1},
        system2_last_rejection=RejectedAttempt(
            attempt=1,
            error_code="E_SCHEMA_TYPE",
            error_detail="guard=G4 node=task expected=open actual=done",
            guard="G4",
            node="task",
            expected="open",
            actual="done",
        ),
        system2_last_committed="proposal:p1:REFLECTION:short summary",
        batch_ids=("b-1",),
        tick_duration_ms=42,
        commands=(
            DispatchCommand(
                command_id=UUID("00000000-0000-4000-8000-000000000030"),
                tick_id=7,
                session_id="d64",
                agent_id="kael",
                decision_id=UUID("00000000-0000-4000-8000-000000000010"),
                action=SpeakTo(
                    type="SPEAK_TO",
                    target_agent_id="barris",
                    dialogue="Witaj, Barris.",
                    tone="warm",
                    rationale="witam sąsiada",
                ),
                commit_tx_id="d64:tick:7:commit",
                graph_version=4,
                issued_at=_NOW,
                idempotency_key="e" * 64,
            ),
        ),
        commit_tx_id="d64:tick:7:commit",
        failure=None,
        trace_id="d64:tick:7",
        started_at=_NOW,
        finished_at=_NOW,
        recorded_digest=None,
    )
    base.update(overrides)
    return TickReport(**base)  # type: ignore[arg-type]


def test_tick_report_roundtrips_python_and_json_with_flat_diagnostics() -> None:
    """INV-SCHEMA-1: a fully populated ``TickReport`` round-trips through both
    ``model_validate(model_dump())`` and ``model_validate_json(model_dump_json())`` with
    equality, serializes flattened diagnostic keys at the agent top level (no nested
    ``diagnostics`` key), and preserves ``deterministic_digest()`` across both round-trips."""
    report = _tick_report()

    dumped = report.model_dump()
    from_dump = TickReport.model_validate(dumped)
    assert from_dump == report
    assert from_dump.deterministic_digest() == report.deterministic_digest()

    json_text = report.model_dump_json()
    from_json = TickReport.model_validate_json(json_text)
    assert from_json == report
    assert from_json.deterministic_digest() == report.deterministic_digest()

    # Flat serialized shape: no nested diagnostics key, all 18 keys at agent top level.
    assert "diagnostics" not in dumped
    agent_dump = dumped["agents"][0]
    assert "diagnostics" not in agent_dump
    for name in TURN_DIAGNOSTIC_FIELDS:
        assert name in agent_dump, name
    assert agent_dump["conflict_retry"] == 1
    assert agent_dump["finish_reason"] == "stop"
    assert agent_dump["transport_cause"] == "TimeoutError: timeout"

    json_dump = json.loads(json_text)
    agent_json = json_dump["agents"][0]
    assert "diagnostics" not in json_dump
    assert "diagnostics" not in agent_json
    for name in TURN_DIAGNOSTIC_FIELDS:
        assert name in agent_json, name

    # A second JSON pass is stable and keeps the digest identical.
    assert (
        TickReport.model_validate_json(from_dump.model_dump_json()).deterministic_digest()
        == report.deterministic_digest()
    )


def test_agent_turn_report_roundtrips_and_exposes_flat_compat_surface() -> None:
    """INV-SCHEMA-2: ``AgentTurnReport`` with all 18 non-default diagnostics round-trips
    through model_validate/model_dump and model_validate_json/model_dump_json with equality
    and a flat serialized shape; the legacy flat-kwarg constructor and the read-only flat
    compatibility properties match the nested ``TurnDiagnostics`` sub-model; a two-pass JSON
    round-trip inside a ``TickReport`` preserves ``deterministic_digest()``."""
    report = _agent_turn_report()
    blank = TurnDiagnostics()

    # All 21 diagnostic fields (18 + D95's three) are populated with non-default values.
    assert len(TURN_DIAGNOSTIC_FIELDS) == 21
    for name in TURN_DIAGNOSTIC_FIELDS:
        assert getattr(_DIAGNOSTICS, name) != getattr(blank, name), name
        assert getattr(report, name) == getattr(_DIAGNOSTICS, name), name
    assert report.diagnostics == _DIAGNOSTICS

    dumped = report.model_dump()
    assert AgentTurnReport.model_validate(dumped) == report
    json_text = report.model_dump_json()
    assert AgentTurnReport.model_validate_json(json_text) == report

    assert "diagnostics" not in dumped
    diagnostics_dump = _DIAGNOSTICS.model_dump()
    for name in TURN_DIAGNOSTIC_FIELDS:
        assert name in dumped, name
        assert dumped[name] == diagnostics_dump[name], name
    json_dump = json.loads(json_text)
    assert "diagnostics" not in json_dump
    for name in TURN_DIAGNOSTIC_FIELDS:
        assert name in json_dump, name

    # The legacy flat-kwarg constructor packs into the same diagnostics sub-model.
    flat_kwargs = {name: getattr(_DIAGNOSTICS, name) for name in TURN_DIAGNOSTIC_FIELDS}
    flat_report = _agent_turn_report(diagnostics=TurnDiagnostics(), **flat_kwargs)
    assert flat_report == report
    assert flat_report.diagnostics == _DIAGNOSTICS

    # The flat model_copy compatibility path updates the sub-model without touching the base.
    copied = report.model_copy(
        update={"conflict_retry": 2, "finish_reason": "length", "target_name_repairs": 3}
    )
    assert copied.conflict_retry == 2
    assert copied.finish_reason == "length"
    assert copied.diagnostics.conflict_retry == 2
    assert copied.diagnostics.finish_reason == "length"
    assert copied.diagnostics.target_name_repairs == 3
    assert report.target_name_repairs == 2
    assert report.conflict_retry == 1
    assert report.finish_reason == "stop"

    # Digest preservation across the flat agent round-trip inside a TickReport.
    tick = _tick_report(agents=(report,))
    roundtripped = TickReport.model_validate_json(tick.model_dump_json())
    assert roundtripped == tick
    assert roundtripped.deterministic_digest() == tick.deterministic_digest()


def test_agent_decision_roundtrips_with_speak_to_dialogue_and_memory_proposals() -> None:
    """INV-SCHEMA-3: an ``AgentDecision`` carrying SPEAK_TO, dialogue, rationale and valid
    BELIEF/OBSERVATION memory proposals round-trips through model_validate/model_dump and
    model_validate_json/model_dump_json with equality and keeps its discriminated action
    payload."""
    decision = AgentDecision(
        decision_id=UUID("00000000-0000-4000-8000-000000000040"),
        session_id="d64",
        tick_id=7,
        agent_id="kael",
        context_id=UUID("00000000-0000-4000-8000-000000000041"),
        action=SpeakTo(
            type="SPEAK_TO",
            target_agent_id="barris",
            dialogue="Witaj, Barris. Masz chwilę?",
            tone="warm",
            rationale="chcę porozmawiać z Barrisem",
        ),
        dialogue="Witaj, Barris. Masz chwilę?",
        task_ref=None,
        memory_proposals=(
            MemoryProposal(
                proposal_id=UUID("00000000-0000-4000-8000-000000000042"),
                kind=MemoryProposalKind.BELIEF,
                predicate="KNOWS_ABOUT",
                target_id="barris",
                statement="Barris wie o długu.",
                confidence=0.8,
                evidence_event_id="evt-1",
            ),
            MemoryProposal(
                proposal_id=UUID("00000000-0000-4000-8000-000000000043"),
                kind=MemoryProposalKind.OBSERVATION,
                predicate="KNOWS_ABOUT",
                target_id="rynek",
                statement="Na rynku jest spokojnie.",
                confidence=0.65,
                evidence_event_id=None,
            ),
        ),
        rationale="chcę porozmawiać z Barrisem",
        confidence=0.75,
    )

    dumped = decision.model_dump()
    assert AgentDecision.model_validate(dumped) == decision
    json_text = decision.model_dump_json()
    assert AgentDecision.model_validate_json(json_text) == decision

    assert dumped["action"]["type"] == "SPEAK_TO"
    assert dumped["action"]["target_agent_id"] == "barris"
    assert dumped["dialogue"] == "Witaj, Barris. Masz chwilę?"
    assert dumped["rationale"] == "chcę porozmawiać z Barrisem"
    assert len(dumped["memory_proposals"]) == 2
    assert {proposal["kind"] for proposal in dumped["memory_proposals"]} == {
        "BELIEF",
        "OBSERVATION",
    }
    json_dump = json.loads(json_text)
    assert json_dump["action"]["type"] == "SPEAK_TO"
    assert json_dump["decision_id"] == str(decision.decision_id)
    assert [proposal["kind"] for proposal in json_dump["memory_proposals"]] == [
        "BELIEF",
        "OBSERVATION",
    ]
    assert json_dump["memory_proposals"][0]["proposal_id"] == str(
        decision.memory_proposals[0].proposal_id
    )
    assert json_dump["memory_proposals"][0]["evidence_event_id"] == "evt-1"
    assert json_dump["memory_proposals"][1]["evidence_event_id"] is None
