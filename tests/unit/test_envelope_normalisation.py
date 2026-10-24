"""D16-T1/T2.1/T3: pre-validation envelope normalisation and attributable failures.

The dirty fixtures are reconstructed from the tracked
``benchmarks/results/external/aborted-attempts.json`` ``error_details`` histogram (the raw payloads
from that aborted attempt are not recoverable — the trace was untracked and the worktree is gone).
The captured shape was measured as *a valid action dict* (a ``BEGIN_TASK`` with its ``task_id`` and
``rationale``) plus extra decision-level siblings: ``target``, ``task_ref`` and a top-level
``rationale`` in every case, and ``agent``/``due_in_ticks``/``type``/``task_id`` in some turns.
``E_SCHEMA_TYPE`` counts were ``type`` 33, ``task_id`` 30, ``target`` 17, ``target_id`` 16,
``agent`` 4, ``due_in_ticks`` 1 (TASKS.md D16 “Where this gate starts”).
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from types import SimpleNamespace

from socius_engine.domain import (
    AgentTurnReport,
    ErrorCode,
    TickReport,
)
from socius_engine.graph.snapshot import GraphContext, GraphNode
from socius_engine.inference import InferenceCapabilities, MockInference
from socius_engine.inference.errors import InferenceClientError, RetryableError
from socius_engine.orchestrator.turn import TurnRunner, normalise_action_envelope

_CONTEXT_ID = "00000000-0000-4000-8000-000000000001"


class _Repo:
    async def open_tasks(self, *_a, **_k):
        return []

    async def recent_events(self, *_a, **_k):
        return []


class _Retriever:
    def __init__(self, ctx: GraphContext) -> None:
        self.repository = _Repo()
        self._ctx = ctx

    async def retrieve(self, *_a, **_k):
        return self._ctx


class _Exec:
    def to_command(self, decision, *, commit_tx_id, graph_version):
        return SimpleNamespace(decision_id=decision.decision_id, turn_id=commit_tx_id)


class _Gate:
    def __init__(self) -> None:
        self.calls = 0

    async def commit_turn(self, ctx, decision, **_kw):
        self.calls += 1
        return SimpleNamespace(
            outcome=SimpleNamespace(replayed=False, turn_id="turn-1", graph_version_after=2)
        )


def _ctx() -> GraphContext:
    return GraphContext(
        root_key="kael",
        tick=3,
        depth=2,
        graph_version=1,
        nodes=(
            GraphNode(key="kael", label="Agent", props={"name": "Kael", "visibility": "PUBLIC"}),
            GraphNode(
                key="t_debt",
                label="Task",
                props={"title": "Ściągnąć dług", "status": "open", "visibility": "PUBLIC"},
            ),
        ),
        edges=(),
    )


def _runner(inference, *, gate=None, ctx=None) -> TurnRunner:
    return TurnRunner(
        retriever=_Retriever(ctx or _ctx()),  # type: ignore[arg-type]
        inference=inference,
        gatekeeper=gate or _Gate(),  # type: ignore[arg-type]
        executor=_Exec(),  # type: ignore[arg-type]
        session_id="s",
    )


def _captured_shape(**overrides) -> dict:
    """A valid BEGIN_TASK decision plus the extra siblings measured on the final tree."""
    payload = {
        "schema_version": "1.0",
        "decision_id": "00000000-0000-4000-8000-000000000000",
        "session_id": "s",
        "tick_id": 3,
        "agent_id": "kael",
        "context_id": _CONTEXT_ID,
        "action": {"type": "BEGIN_TASK", "task_id": "t_debt", "rationale": "zaczynam"},
        "task_ref": {"task_id": "t_debt", "title": "Ściągnąć dług", "status": "open"},
        "rationale": "zaczynam",
        # the measured drift: valid values, wrong level, never relocated on a guess
        "target": "t_debt",
        "agent": "kael",
        "due_in_ticks": 2,
        "type": "BEGIN_TASK",
        "task_id": "t_debt",
    }
    payload.update(overrides)
    return payload


def _wait(**overrides) -> dict:
    payload = {
        "action": {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"},
        "rationale": "obserwuje",
    }
    payload.update(overrides)
    return payload


# -- T1.1 extra decision-level keys are dropped, not rejected -------------------


async def test_extra_decision_keys_are_dropped_before_validation():
    """The captured shape must be accepted on attempt 1 — the extras cost no repair attempt."""
    captured = _captured_shape()
    snapshot = json.loads(json.dumps(captured))
    cleaned, histogram = normalise_action_envelope(captured)
    assert captured == snapshot  # pure: the input is never mutated
    assert cleaned is not captured
    assert histogram == {
        "agent": 1,
        "due_in_ticks": 1,
        "target": 1,
        "task_id": 1,
        "type": 1,
    }
    assert set(cleaned) == {
        "schema_version",
        "decision_id",
        "session_id",
        "tick_id",
        "agent_id",
        "context_id",
        "action",
        "task_ref",
        "rationale",
    }

    gate = _Gate()
    runner = _runner(MockInference([json.dumps(captured)]), gate=gate)
    result = await runner.run("kael", 3)

    assert result.report.attempts == 1
    assert result.report.rejected_attempts == ()
    assert result.report.degraded is False
    assert result.decision is not None
    assert gate.calls == 1
    # diagnostics-only telemetry: every extra sibling is visible in the histogram
    assert result.report.dropped_keys == 5
    assert result.report.dropped_key_histogram == histogram


async def test_extra_action_keys_are_dropped():
    """`tone` on WAIT is the exact shape X2-T2.2 deferred; the extra key must be dropped."""
    payload = _wait(action={"type": "WAIT", "duration_ticks": 1, "rationale": "x", "tone": "warm"})
    payload["action"]["target"] = "a:barris"
    gate = _Gate()
    result = await _runner(MockInference([json.dumps(payload)]), gate=gate).run("kael", 3)

    assert result.report.attempts == 1
    assert result.report.rejected_attempts == ()
    assert result.decision is not None
    assert gate.calls == 1
    assert result.report.dropped_key_histogram == {"action.target": 1, "action.tone": 1}


async def test_normalisation_does_not_map_ambiguous_target():
    """`target` is ambiguous (agent/location/task): it is dropped, never renamed."""
    payload = _wait(target="t_debt", target_id="t_debt")
    gate = _Gate()
    result = await _runner(MockInference([json.dumps(payload)]), gate=gate).run("kael", 3)

    assert result.decision is not None
    action = result.decision.action
    for invented in ("target_agent_id", "target_location_id", "task_id", "target_id"):
        assert not hasattr(action, invented), invented
    assert result.report.dropped_key_histogram["target"] == 1
    # `target_id` is not a decision-level field either, and it is not mapped into the action
    assert result.report.dropped_key_histogram["target_id"] == 1
    assert action.type == "WAIT"


# -- T1.2 hoisting is present-value-only ---------------------------------------


async def test_top_level_rationale_is_hoisted_into_the_action():
    payload = _wait(action={"type": "WAIT", "duration_ticks": 1}, rationale="czekam na barrisa")
    gate = _Gate()
    result = await _runner(MockInference([json.dumps(payload)]), gate=gate).run("kael", 3)

    assert result.report.attempts == 1
    assert result.report.rejected_attempts == ()
    assert result.decision is not None
    assert gate.calls == 1
    assert result.decision.action.rationale == "czekam na barrisa"
    # hoisting is not dropping: the decision-level copy stays (AgentDecision requires it)
    assert result.decision.rationale == "czekam na barrisa"
    assert result.report.dropped_keys == 0


async def test_missing_rationale_is_still_rejected():
    """Nowhere to hoist from: the same E_SCHEMA_MISSING_FIELD as before D16."""
    payload = _wait(action={"type": "WAIT", "duration_ticks": 1})
    payload.pop("rationale")
    cleaned, histogram = normalise_action_envelope(payload)
    assert "rationale" not in cleaned["action"]  # never invented
    assert histogram == {}

    gate = _Gate()
    bad = json.dumps(payload)
    result = await _runner(MockInference([bad, bad, bad]), gate=gate).run("kael", 3)

    assert result.decision is None
    assert result.report.degraded is True
    assert gate.calls == 0
    first = result.report.rejected_attempts[0]
    assert first.error_code == ErrorCode.E_SCHEMA_MISSING_FIELD.value
    assert "rationale" in first.error_detail


# -- T1.3 dropping cannot mask a missing value ---------------------------------


async def test_dropping_extra_keys_does_not_satisfy_required_fields():
    """A decision-level `task_id` is not a substitute for the action's required one."""
    payload = _captured_shape(
        action={"type": "BEGIN_TASK", "rationale": "zaczynam"},
        task_ref=None,
    )
    payload.pop("task_ref")
    cleaned, histogram = normalise_action_envelope(payload)
    assert "task_id" not in cleaned["action"]  # not relocated
    assert histogram["task_id"] == 1

    gate = _Gate()
    bad = json.dumps(payload)
    result = await _runner(MockInference([bad, bad, bad]), gate=gate).run("kael", 3)

    assert result.decision is None
    assert gate.calls == 0
    first = result.report.rejected_attempts[0]
    assert first.error_code == ErrorCode.E_SCHEMA_MISSING_FIELD.value
    assert "task_id" in first.error_detail


# -- T1.4 one rejection per provider attempt survives --------------------------


async def test_normalisation_adds_no_second_rejection():
    """A payload that still fails after normalisation yields one record, not two (X2-T2d)."""
    still_bad = _wait(action={"type": "WAIT", "duration_ticks": 1, "tone": "warm"})
    still_bad.pop("rationale")
    good = _wait()
    gate = _Gate()
    result = await _runner(MockInference([json.dumps(still_bad), json.dumps(good)]), gate=gate).run(
        "kael", 3
    )

    assert result.report.attempts == 2
    assert [a.error_code for a in result.report.rejected_attempts] == [
        ErrorCode.E_SCHEMA_MISSING_FIELD.value
    ]
    assert result.decision is not None
    assert gate.calls == 1
    # the dropped action key is still counted for the failed attempt
    assert result.report.dropped_key_histogram == {"action.tone": 1}


# -- T3 dropped-key telemetry is diagnostics, not replay state -----------------


def _tick(report: AgentTurnReport) -> TickReport:
    now = datetime.now(UTC)
    return TickReport(
        session_id="s",
        tick_id=3,
        status="COMMIT",
        rng_seed=42,
        graph_version_before=1,
        graph_version_after=2,
        agents=(report,),
        trace_id="t",
        started_at=now,
        finished_at=now,
    )


async def test_dropped_keys_are_counted_and_do_not_change_the_digest():
    dirty = _wait(target="t_debt")
    dirty["action"]["tone"] = "warm"
    dirty["action"]["target_id"] = "t_debt"
    clean = _wait()

    dirty_result = await _runner(MockInference([json.dumps(dirty)])).run("kael", 3)
    clean_result = await _runner(MockInference([json.dumps(clean)])).run("kael", 3)

    assert dirty_result.report.degraded is False and clean_result.report.degraded is False
    assert dirty_result.report.dropped_keys == 3
    assert dirty_result.report.dropped_key_histogram == {
        "action.target_id": 1,
        "action.tone": 1,
        "target": 1,
    }
    assert clean_result.report.dropped_keys == 0
    assert clean_result.report.dropped_key_histogram == {}

    # the telemetry is the *only* difference between the two committed turns …
    stripped = dirty_result.report.model_copy(
        update={"dropped_keys": 0, "dropped_key_histogram": {}}
    )
    assert stripped == clean_result.report
    # … so the replay checksum must be identical
    assert (
        _tick(dirty_result.report).deterministic_digest()
        == _tick(clean_result.report).deterministic_digest()
    )


# -- T2.1 the failure is attributable ------------------------------------------


class _FailingInference:
    def __init__(self, exc: BaseException) -> None:
        self._exc = exc

    async def probe(self):
        return InferenceCapabilities(provider="mock", supports_json_schema=True)

    async def generate(self, *_a, **_kw):
        raise self._exc


async def test_transport_failure_records_the_cause():
    """Timeout vs 429 vs 5xx must be distinguishable from the trace alone (D16-T2.1)."""
    exc = InferenceClientError(
        "inference failed after 3 attempts",
        attempts=3,
        cause=RetryableError("retryable HTTP 429"),
    )
    gate = _Gate()
    result = await _runner(_FailingInference(exc), gate=gate).run("kael", 3)  # type: ignore[arg-type]

    report = result.report
    assert report.degraded is True
    assert report.fallback_reason == "InferenceClientError"
    assert report.last_error == "InferenceClientError: inference failed after 3 attempts"
    assert report.transport_cause is not None
    assert "RetryableError" in report.transport_cause
    assert "429" in report.transport_cause
    assert gate.calls == 0
    assert len(report.rejected_attempts) == 1
    rejection = report.rejected_attempts[0]
    assert rejection.error_code == "InferenceClientError"  # the metric split keys on this
    assert rejection.error_detail == report.transport_cause


async def test_capability_failure_uses_the_exception_as_its_own_cause():
    from socius_engine.inference import CapabilityError

    gate = _Gate()
    result = await _runner(
        _FailingInference(CapabilityError("no structured output")), gate=gate
    ).run("kael", 3)  # type: ignore[arg-type]

    assert result.report.fallback_reason == "CapabilityError"
    assert result.report.transport_cause == "CapabilityError: no structured output"
