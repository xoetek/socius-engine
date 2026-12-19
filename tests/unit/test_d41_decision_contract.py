"""D41: decision-contract robustness — alias rename, type inference, wrapper unwrap, tone.

Each test is the acceptance evidence for one row of ``docs/engineering/TASKS.md`` D41:

* A1 — documented action aliases are renamed value-preservingly, never overwrite a canonical
  value, and conflicting aliases are left to the validator;
* A2 — an action ``type`` is inferred only when exactly one shape is determined by the fields;
* A3 — a single-key action wrapper is unwrapped, any other shape is untouched;
* A4 — an unknown ``tone`` is coerced to ``"neutral"`` and counted, canonical/absent pass.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

from socius_engine.domain import AgentTurnReport, ErrorCode, TickReport
from socius_engine.graph.snapshot import GraphContext, GraphNode
from socius_engine.inference import InferenceCapabilities, InferenceOutcome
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


def _ctx(*, task_status: str = "open") -> GraphContext:
    return GraphContext(
        root_key="kael",
        tick=3,
        depth=2,
        graph_version=1,
        nodes=(
            GraphNode(key="kael", label="Agent", props={"name": "Kael", "visibility": "PUBLIC"}),
            GraphNode(
                key="barris", label="Agent", props={"name": "Barris", "visibility": "PUBLIC"}
            ),
            GraphNode(
                key="rynek", label="Location", props={"name": "Rynek", "visibility": "PUBLIC"}
            ),
            GraphNode(key="noz", label="Item", props={"name": "Nóż", "visibility": "PUBLIC"}),
            GraphNode(
                key="t_debt",
                label="Task",
                props={
                    "title": "Ściągnąć dług",
                    "status": task_status,
                    "visibility": "PUBLIC",
                },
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


class _ScriptedModel:
    """Scripted provider surface: an ``InferenceOutcome`` or a raw payload dict per attempt."""

    def __init__(self, script: list[Any]) -> None:
        self._script = list(script)

    async def probe(self):
        return InferenceCapabilities(provider="mock", supports_json_schema=True)

    async def generate(self, messages, *, max_tokens=None, **_kw):
        item = self._script.pop(0) if self._script else InferenceOutcome(content="{}", attempts=1)
        if isinstance(item, BaseException):
            raise item
        if isinstance(item, dict):
            return InferenceOutcome(content=json.dumps(item), attempts=1, finish_reason="stop")
        return item


def _decision(action: dict[str, Any], **overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {"action": action, "rationale": "bo tak"}
    payload.update(overrides)
    return payload


def _repeat(payload: dict[str, Any]) -> list[dict[str, Any]]:
    return [payload, payload, payload]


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


# -- A1: alias rename matrix (value-preserving, one canonical key) -------------


async def test_speak_to_target_aliases_are_renamed():
    for alias in ("target", "target_id"):
        payload = _decision(
            {
                "type": "SPEAK_TO",
                alias: "a:barris",
                "dialogue": "Oddaj dług.",
                "rationale": "mówię",
            }
        )
        gate = _Gate()
        result = await _runner(_ScriptedModel([payload]), gate=gate).run("kael", 3)

        assert result.report.attempts == 1, alias
        assert result.report.degraded is False, alias
        assert result.decision is not None, alias
        assert result.decision.action.type == "SPEAK_TO"
        assert result.decision.action.target_agent_id == "a:barris"
        assert gate.calls == 1
        assert result.report.aliased_key_histogram == {
            f"action.{alias}->target_agent_id": 1,
        }
        assert result.report.dropped_key_histogram == {}


async def test_speak_to_dialogue_aliases_are_renamed():
    for alias in ("message", "text", "utterance", "content"):
        payload = _decision(
            {
                "type": "SPEAK_TO",
                "target_agent_id": "a:barris",
                alias: "Oddaj dług.",
                "rationale": "mówię",
            }
        )
        result = await _runner(_ScriptedModel([payload])).run("kael", 3)

        assert result.report.attempts == 1, alias
        assert result.report.degraded is False, alias
        assert result.decision is not None, alias
        assert result.decision.action.dialogue == "Oddaj dług."
        assert result.decision.dialogue == "Oddaj dług."
        assert result.report.aliased_key_histogram == {f"action.{alias}->dialogue": 1}
        assert result.report.dropped_key_histogram == {}


async def test_interact_with_target_aliases_are_renamed():
    for alias in ("target", "target_id"):
        payload = _decision(
            {
                "type": "INTERACT_WITH",
                alias: "i:noz",
                "verb": "TAKE",
                "rationale": "biorę",
            }
        )
        result = await _runner(_ScriptedModel([payload])).run("kael", 3)

        assert result.report.attempts == 1, alias
        assert result.decision is not None, alias
        assert result.decision.action.target_object_id == "i:noz"
        assert result.report.aliased_key_histogram == {
            f"action.{alias}->target_object_id": 1,
        }
        assert result.report.dropped_key_histogram == {}


async def test_move_to_target_aliases_are_renamed():
    for alias in ("target", "target_id"):
        payload = _decision(
            {
                "type": "MOVE_TO",
                alias: "l:rynek",
                "rationale": "idę",
            }
        )
        result = await _runner(_ScriptedModel([payload])).run("kael", 3)

        assert result.report.attempts == 1, alias
        assert result.decision is not None, alias
        assert result.decision.action.target_location_id == "l:rynek"
        assert result.report.aliased_key_histogram == {
            f"action.{alias}->target_location_id": 1,
        }
        assert result.report.dropped_key_histogram == {}


async def test_task_target_aliases_are_renamed():
    cases = (
        ({"type": "BEGIN_TASK"}, "BEGIN_TASK"),
        ({"type": "COMPLETE_TASK", "outcome": "SUCCESS"}, "COMPLETE_TASK"),
    )
    for extra, expected_type in cases:
        for alias in ("target", "target_id"):
            payload = _decision({**extra, alias: "t_debt", "rationale": "zadanie"})
            gate = _Gate()
            ctx = _ctx(task_status="in_progress" if expected_type == "COMPLETE_TASK" else "open")
            result = await _runner(_ScriptedModel([payload]), gate=gate, ctx=ctx).run("kael", 3)

            assert result.report.attempts == 1, (expected_type, alias)
            assert result.decision is not None, (expected_type, alias)
            assert result.decision.action.type == expected_type
            assert result.decision.action.task_id == "t_debt"
            # the renamed task_id is visible to the context metadata fill
            assert result.decision.task_ref is not None
            assert result.decision.task_ref.task_id == "t_debt"
            assert result.report.aliased_key_histogram == {f"action.{alias}->task_id": 1}
            assert gate.calls == 1


async def test_alias_rename_never_overwrites_a_present_canonical_value():
    payload = _decision(
        {
            "type": "SPEAK_TO",
            "target_agent_id": "a:barris",
            "target": "a:kael",
            "dialogue": "Oddaj dług.",
            "text": "inna treść",
            "rationale": "mówię",
        }
    )
    result = await _runner(_ScriptedModel([payload])).run("kael", 3)

    assert result.decision is not None
    assert result.decision.action.target_agent_id == "a:barris"
    assert result.decision.action.dialogue == "Oddaj dług."
    assert result.report.aliased_key_histogram == {}
    # unconsumed aliases are dropped exactly as before D41
    assert result.report.dropped_key_histogram == {"action.target": 1, "action.text": 1}


async def test_conflicting_aliases_are_left_to_the_validator():
    action = {
        "type": "SPEAK_TO",
        "target": "a:barris",
        "target_id": "a:kael",
        "dialogue": "Oddaj dług.",
        "rationale": "mówię",
    }
    cleaned, histogram = normalise_action_envelope(_decision(action))
    assert "target_agent_id" not in cleaned["action"]  # no value was guessed
    assert histogram == {"action.target": 1, "action.target_id": 1}

    payload = _decision(action)
    gate = _Gate()
    result = await _runner(_ScriptedModel(_repeat(payload)), gate=gate).run("kael", 3)

    assert result.decision is None
    assert result.report.degraded is True
    assert gate.calls == 0
    first = result.report.rejected_attempts[0]
    assert first.error_code == ErrorCode.E_SCHEMA_MISSING_FIELD.value
    assert "target_agent_id" in first.error_detail
    assert result.report.aliased_key_histogram == {}
    # three attempts, each counted: the conflict is never resolved by guessing
    assert result.report.attempts == 3
    assert result.report.dropped_key_histogram == {"action.target": 3, "action.target_id": 3}


# -- A2: unambiguous type inference only ---------------------------------------


def test_verb_infers_interact_with_with_or_without_an_object():
    from socius_engine.orchestrator.turn import TurnRunner

    for action in ({"verb": "TAKE"}, {"verb": "TAKE", "target_object_id": "i:noz"}):
        inferred: dict[str, int] = {}
        out = TurnRunner._coerce_action_shape({"action": action}, inferred=inferred)
        assert out["action"]["type"] == "INTERACT_WITH"
        assert inferred == {"INTERACT_WITH": 1}


async def test_dialogue_plus_target_infers_speak_to():
    for dialogue_key, target_key in (
        ("dialogue", "target_agent_id"),
        ("message", "target"),
        ("text", "target_id"),
        ("utterance", "target"),
        ("content", "target_agent_id"),
    ):
        payload = _decision({dialogue_key: "Oddaj dług.", target_key: "a:barris"})
        result = await _runner(_ScriptedModel([payload])).run("kael", 3)

        assert result.report.attempts == 1, (dialogue_key, target_key)
        assert result.decision is not None, (dialogue_key, target_key)
        assert result.decision.action.type == "SPEAK_TO"
        assert result.decision.action.target_agent_id == "a:barris"
        assert result.decision.action.dialogue == "Oddaj dług."
        assert result.report.inferred_type_histogram == {"SPEAK_TO": 1}


async def test_task_fields_infer_begin_and_complete_task():
    begin = _decision({"task_id": "t_debt"})
    result = await _runner(_ScriptedModel([begin])).run("kael", 3)
    assert result.report.attempts == 1
    assert result.decision is not None
    assert result.decision.action.type == "BEGIN_TASK"
    assert result.report.inferred_type_histogram == {"BEGIN_TASK": 1}

    complete = _decision({"task_id": "t_debt", "outcome": "SUCCESS"})
    result = await _runner(_ScriptedModel([complete]), ctx=_ctx(task_status="in_progress")).run(
        "kael", 3
    )
    assert result.report.attempts == 1
    assert result.decision is not None
    assert result.decision.action.type == "COMPLETE_TASK"
    assert result.decision.action.outcome == "SUCCESS"
    assert result.report.inferred_type_histogram == {"COMPLETE_TASK": 1}


async def test_location_field_infers_move_to():
    payload = _decision({"target_location_id": "l:rynek"})
    result = await _runner(_ScriptedModel([payload])).run("kael", 3)
    assert result.report.attempts == 1
    assert result.decision is not None
    assert result.decision.action.type == "MOVE_TO"
    assert result.report.inferred_type_histogram == {"MOVE_TO": 1}


async def test_empty_or_duration_only_action_infers_wait():
    for action in ({}, {"duration_ticks": 2}):
        payload = _decision(dict(action))
        result = await _runner(_ScriptedModel([payload])).run("kael", 3)
        assert result.report.attempts == 1, action
        assert result.decision is not None, action
        assert result.decision.action.type == "WAIT"
        assert result.report.inferred_type_histogram == {"WAIT": 1}


async def test_two_shapes_still_fail_unknown_action():
    payload = _decision({"verb": "TAKE", "target_location_id": "l:rynek"})
    result = await _runner(_ScriptedModel(_repeat(payload))).run("kael", 3)

    assert result.decision is None
    assert result.report.degraded is True
    first = result.report.rejected_attempts[0]
    assert first.error_code == ErrorCode.E_UNKNOWN_ACTION.value
    assert result.report.inferred_type_histogram == {}


async def test_no_matching_shape_still_fails_unknown_action():
    for action in ({"dialogue": "bez celu"}, {"foo": "bar"}):
        payload = _decision(dict(action))
        result = await _runner(_ScriptedModel(_repeat(payload))).run("kael", 3)
        assert result.decision is None, action
        assert result.report.degraded is True, action
        assert result.report.rejected_attempts[0].error_code == ErrorCode.E_UNKNOWN_ACTION.value
        assert result.report.inferred_type_histogram == {}


# -- A3: bounded wrapper unwrap ------------------------------------------------


async def test_single_key_action_wrapper_is_unwrapped():
    payload = _decision(
        {
            "SPEAK_TO": {
                "target_agent_id": "a:barris",
                "dialogue": "Oddaj dług.",
                "rationale": "mówię",
            }
        }
    )
    gate = _Gate()
    result = await _runner(_ScriptedModel([payload]), gate=gate).run("kael", 3)

    assert result.report.attempts == 1
    assert result.decision is not None
    assert result.decision.action.type == "SPEAK_TO"
    assert result.report.unwrapped_action_wrapper == {"SPEAK_TO": 1}
    assert gate.calls == 1


def test_wrapper_unwrap_leaves_other_shapes_untouched():
    from socius_engine.orchestrator.turn import TurnRunner

    cases = (
        {"SPEAK_TO": {"dialogue": "x"}, "WAIT": {"duration_ticks": 1}},  # two keys
        {"SPEAK_TO": {"dialogue": "x"}, "rationale": "x"},  # two keys
        {"DANCE": {"dialogue": "x"}},  # unknown key
        {"SPEAK_TO": "not an object"},  # non-object value
    )
    for action in cases:
        unwrapped: dict[str, int] = {}
        out = TurnRunner._coerce_action_shape({"action": dict(action)}, unwrapped=unwrapped)
        assert out["action"] == action, action
        assert "type" not in out["action"], action
        assert unwrapped == {}, action


# -- A4: tone tolerance --------------------------------------------------------


async def test_unknown_tone_is_coerced_to_neutral_and_counted():
    payload = _decision(
        {
            "type": "SPEAK_TO",
            "target_agent_id": "a:barris",
            "dialogue": "Oddaj dług.",
            "tone": "sarcastic",
            "rationale": "mówię",
        }
    )
    gate = _Gate()
    result = await _runner(_ScriptedModel([payload]), gate=gate).run("kael", 3)

    assert result.report.attempts == 1
    assert result.decision is not None
    assert result.decision.action.tone == "neutral"
    assert result.report.tone_unknown == 1
    assert gate.calls == 1
    # the stray tone is not also counted as a dropped key
    assert result.report.dropped_key_histogram == {}


async def test_canonical_tones_pass_and_absent_tone_defaults():
    for tone in ("neutral", "warm", "cold", "hostile", "pleading"):
        payload = _decision(
            {
                "type": "SPEAK_TO",
                "target_agent_id": "a:barris",
                "dialogue": f"ton {tone}",
                "tone": tone,
                "rationale": "mówię",
            }
        )
        result = await _runner(_ScriptedModel([payload])).run("kael", 3)
        assert result.decision is not None, tone
        assert result.decision.action.tone == tone
        assert result.report.tone_unknown == 0

    absent = _decision(
        {
            "type": "SPEAK_TO",
            "target_agent_id": "a:barris",
            "dialogue": "bez tonu",
            "rationale": "mówię",
        }
    )
    result = await _runner(_ScriptedModel([absent])).run("kael", 3)
    assert result.decision is not None
    assert result.decision.action.tone == "neutral"
    assert result.report.tone_unknown == 0


async def test_stray_tone_on_non_speak_action_is_still_dropped():
    payload = _decision(
        {
            "type": "WAIT",
            "duration_ticks": 1,
            "tone": "warm",
            "rationale": "czekam",
        }
    )
    result = await _runner(_ScriptedModel([payload])).run("kael", 3)

    assert result.report.attempts == 1
    assert result.decision is not None
    assert result.decision.action.type == "WAIT"
    assert result.report.dropped_key_histogram == {"action.tone": 1}
    assert result.report.tone_unknown == 0


# -- telemetry is diagnostics, not replay state --------------------------------


async def test_d41_telemetry_is_recorded_and_digest_neutral():
    aliased = _decision(
        {
            "type": "SPEAK_TO",
            "target": "a:barris",
            "message": "Oddaj dług.",
            "tone": "sarcastic",
        }
    )
    clean = _decision(
        {
            "type": "SPEAK_TO",
            "target_agent_id": "a:barris",
            "dialogue": "Oddaj dług.",
            "tone": "neutral",
        }
    )
    dirty_result = await _runner(_ScriptedModel([aliased])).run("kael", 3)
    clean_result = await _runner(_ScriptedModel([clean])).run("kael", 3)
    assert dirty_result.decision is not None and clean_result.decision is not None

    dirty_report = dirty_result.report
    assert dirty_report.aliased_key_histogram == {
        "action.message->dialogue": 1,
        "action.target->target_agent_id": 1,
    }
    assert dirty_report.tone_unknown == 1
    # trace serialisation carries the telemetry
    dumped = _tick(dirty_report).model_dump(mode="json")["agents"][0]
    assert dumped["aliased_key_histogram"] == dirty_report.aliased_key_histogram
    assert dumped["tone_unknown"] == 1

    stripped = dirty_report.model_copy(
        update={
            "aliased_key_histogram": {},
            "inferred_type_histogram": {},
            "unwrapped_action_wrapper": {},
            "tone_unknown": 0,
        }
    )
    assert stripped == clean_result.report
    assert (
        _tick(dirty_report).deterministic_digest()
        == _tick(clean_result.report).deterministic_digest()
    )
