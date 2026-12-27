"""D20: repair-rate and dialogue-degeneracy fixes (T1–T4).

Each test is the acceptance evidence for one row of `docs/engineering/TASKS.md`:

* A1/A2 — the action→decision hoist for ``rationale``/``dialogue``;
* A3 — the hoist never invents or overwrites a value;
* A4 — one pass, idempotent;
* A5 — hoisted-key telemetry is counted and digest-neutral;
* A6 — parse failures carry ``finish_reason``/``completion_tokens`` and truncation is named;
* A7 — empty responses are retried at a double budget, then named ``E_EMPTY_RESPONSE``;
* A8 — the repair message names the JSON pointer and the action's field list;
* A9 — the repeat-dialogue gate blocks, normalises, counts and recovers.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

from socius_engine.domain import (
    AgentTurnReport,
    ErrorCode,
    RejectedAttempt,
    TickReport,
    WaitAction,
)
from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode
from socius_engine.inference import InferenceCapabilities, InferenceOutcome
from socius_engine.inference.errors import InferenceClientError, RetryableError
from socius_engine.orchestrator.turn import (
    DIALOGUE_SIMILARITY_THRESHOLD,
    MAX_ATTEMPTS,
    MAX_DECISION_TOKENS,
    TurnRunner,
    action_field_names,
    normalise_action_envelope,
    normalise_dialogue,
)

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
                key="barris", label="Agent", props={"name": "Barris", "visibility": "PUBLIC"}
            ),
            GraphNode(key="karczma", label="Location", props={"visibility": "PUBLIC"}),
        ),
        edges=(
            GraphEdge(type="LOCATED_IN", source="kael", target="karczma", props={}),
            GraphEdge(type="LOCATED_IN", source="barris", target="karczma", props={}),
        ),
    )


def _runner(inference, *, gate=None, ctx=None) -> TurnRunner:
    return TurnRunner(
        retriever=_Retriever(ctx or _ctx()),  # type: ignore[arg-type]
        inference=inference,
        gatekeeper=gate or _Gate(),  # type: ignore[arg-type]
        executor=_Exec(),  # type: ignore[arg-type]
        session_id="s",
    )


def _wait(*, rationale: str | None = "obserwuje", action_rationale: str | None = None) -> dict:
    action: dict[str, Any] = {"type": "WAIT", "duration_ticks": 1}
    value = rationale if action_rationale is None else action_rationale
    if value is not None:
        action["rationale"] = value
    payload: dict[str, Any] = {"action": action}
    if rationale is not None:
        payload["rationale"] = rationale
    return payload


def _speak(dialogue: str, *, action_rationale: str | None = "mówię") -> dict:
    action: dict[str, Any] = {
        "type": "SPEAK_TO",
        "target_agent_id": "a:barris",
        "dialogue": dialogue,
    }
    if action_rationale is not None:
        action["rationale"] = action_rationale
    return {"action": action}


class _ScriptedModel:
    """Scripted provider surface: an ``InferenceOutcome`` or an exception per attempt."""

    def __init__(self, script: list[Any]) -> None:
        self._script = list(script)
        self.budgets: list[int | None] = []
        self.messages: list[list[Mapping[str, str]]] = []

    async def probe(self):
        return InferenceCapabilities(provider="mock", supports_json_schema=True)

    async def generate(self, messages, *, max_tokens=None, **_kw):
        self.budgets.append(max_tokens)
        self.messages.append(list(messages))
        item = self._script.pop(0) if self._script else InferenceOutcome(content="{}", attempts=1)
        if isinstance(item, BaseException):
            raise item
        if isinstance(item, dict):
            return InferenceOutcome(content=json.dumps(item), attempts=1, finish_reason="stop")
        return item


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


# -- A1/A2: hoist in both directions ------------------------------------------


async def test_action_rationale_is_hoisted_to_the_decision_level():
    """The measured residual: ``action.<TYPE>.rationale`` present, decision-level rationale absent."""
    payload = _wait(rationale=None, action_rationale="czekam na barrisa")
    assert "rationale" not in payload
    gate = _Gate()
    runner = _runner(_ScriptedModel([payload]), gate=gate)

    result = await runner.run("kael", 3)

    assert result.report.attempts == 1
    assert result.report.rejected_attempts == ()
    assert result.report.degraded is False
    assert result.decision is not None
    assert result.decision.rationale == "czekam na barrisa"
    assert result.decision.action.rationale == "czekam na barrisa"
    assert gate.calls == 1
    assert result.report.hoisted_keys == 1
    assert result.report.hoisted_key_histogram == {"rationale": 1}


async def test_dialogue_is_hoisted_when_only_the_action_carries_it():
    """``SPEAK_TO`` with the dialogue only inside the action is accepted on attempt 1."""
    payload = _speak("Barris, oddaj dług.")
    payload["rationale"] = "mówię"
    gate = _Gate()
    runner = _runner(_ScriptedModel([payload]), gate=gate)

    result = await runner.run("kael", 3)

    assert result.report.attempts == 1
    assert result.report.rejected_attempts == ()
    assert result.decision is not None
    assert result.decision.dialogue == "Barris, oddaj dług."
    assert result.decision.action.dialogue == "Barris, oddaj dług."
    assert gate.calls == 1
    assert result.report.hoisted_key_histogram == {"dialogue": 1}


# -- A3: never invents, never overwrites --------------------------------------


async def test_missing_rationale_everywhere_is_still_rejected():
    payload = _wait(rationale=None, action_rationale=None)
    cleaned, histogram = normalise_action_envelope(payload, hoisted={})
    assert "rationale" not in cleaned
    assert "rationale" not in cleaned["action"]
    assert histogram == {}

    gate = _Gate()
    result = await _runner(_ScriptedModel([payload, payload, payload]), gate=gate).run("kael", 3)

    assert result.decision is None
    assert result.report.degraded is True
    assert gate.calls == 0
    first = result.report.rejected_attempts[0]
    assert first.error_code == ErrorCode.E_SCHEMA_MISSING_FIELD.value
    assert "rationale" in first.error_detail
    assert result.report.hoisted_keys == 0


async def test_hoist_does_not_overwrite_a_present_value():
    """Both levels carry a value: the hoist is not a merge, so neither side changes."""
    payload = _wait(rationale="powód decyzji", action_rationale="powód akcji")
    hoisted: dict[str, int] = {}
    cleaned, _ = normalise_action_envelope(payload, hoisted=hoisted)

    assert cleaned["rationale"] == "powód decyzji"
    assert cleaned["action"]["rationale"] == "powód akcji"
    assert hoisted == {}

    gate = _Gate()
    result = await _runner(_ScriptedModel([payload]), gate=gate).run("kael", 3)
    assert result.decision is not None
    assert result.decision.rationale == "powód decyzji"
    assert result.decision.action.rationale == "powód akcji"
    assert result.report.hoisted_keys == 0
    assert gate.calls == 1


# -- A4: one pass, idempotent --------------------------------------------------


def test_hoist_is_idempotent():
    payload = _speak("Barris, dość")
    payload.update({"rationale": None, "dialogue": None})
    payload.pop("rationale")
    payload.pop("dialogue")

    first_hoists: dict[str, int] = {}
    first, dropped_first = normalise_action_envelope(payload, hoisted=first_hoists)
    second_hoists: dict[str, int] = {}
    second, dropped_second = normalise_action_envelope(first, hoisted=second_hoists)

    assert first == second
    assert dropped_first == dropped_second == {}
    assert first_hoists == {"rationale": 1, "dialogue": 1}
    assert second_hoists == {}


# -- A5: hoisted telemetry is counted and digest-neutral -----------------------


async def test_hoisted_keys_are_counted_and_do_not_change_the_digest():
    hoisted_payload = _wait(rationale=None, action_rationale="obserwuje")
    plain_payload = _wait(rationale="obserwuje", action_rationale="obserwuje")

    hoisted = await _runner(_ScriptedModel([hoisted_payload])).run("kael", 3)
    plain = await _runner(_ScriptedModel([plain_payload])).run("kael", 3)

    assert hoisted.report.degraded is False and plain.report.degraded is False
    assert hoisted.report.hoisted_key_histogram == {"rationale": 1}
    assert plain.report.hoisted_key_histogram == {}

    stripped = hoisted.report.model_copy(update={"hoisted_keys": 0, "hoisted_key_histogram": {}})
    assert stripped == plain.report
    assert (
        _tick(hoisted.report).deterministic_digest() == _tick(plain.report).deterministic_digest()
    )


# -- A6: parse failures are attributable --------------------------------------


async def test_truncated_json_is_retried_with_the_larger_budget():
    """``finish_reason=length`` is a token-budget cut (``E_TRUNCATED``), not a schema failure."""
    model = _ScriptedModel(
        [
            InferenceOutcome(content='{"action":', attempts=1, finish_reason="length"),
            _wait(),
        ]
    )
    gate = _Gate()
    result = await _runner(model, gate=gate).run("kael", 3)

    assert result.report.attempts == 2
    assert result.report.degraded is False
    assert [a.error_code for a in result.report.rejected_attempts] == ["E_TRUNCATED"]
    assert model.budgets == [MAX_DECISION_TOKENS, MAX_DECISION_TOKENS * 2]
    assert result.report.finish_reason == "stop"
    assert gate.calls == 1


async def test_broken_json_at_stop_is_one_rejection():
    """Broken JSON with ``finish_reason=stop`` is one ``E_JSON_PARSE`` and no budget change."""
    broken = InferenceOutcome(
        content='{"action": {"type": "WAIT"',
        attempts=1,
        finish_reason="stop",
        completion_tokens=42,
    )
    model = _ScriptedModel([broken, _wait()])
    gate = _Gate()
    result = await _runner(model, gate=gate).run("kael", 3)

    assert [a.error_code for a in result.report.rejected_attempts] == ["E_JSON_PARSE"]
    detail = result.report.rejected_attempts[0].error_detail
    assert "finish_reason=stop" in detail
    assert "completion_tokens=42" in detail
    assert model.budgets == [MAX_DECISION_TOKENS, MAX_DECISION_TOKENS]
    assert result.report.degraded is False
    assert gate.calls == 1


# -- A7: empty responses are retried, then named -------------------------------


def _empty() -> InferenceClientError:
    return InferenceClientError(
        "inference failed after 3 attempts", attempts=3, cause=RetryableError("empty response")
    )


async def test_empty_response_is_retried_at_a_double_budget():
    model = _ScriptedModel([_empty(), _wait()])
    gate = _Gate()
    result = await _runner(model, gate=gate).run("kael", 3)

    assert model.budgets == [MAX_DECISION_TOKENS, MAX_DECISION_TOKENS * 2]
    assert result.report.attempts == 2
    assert result.report.degraded is False
    assert result.report.rejected_attempts == ()  # the retry is not a rejection
    assert any("E_EMPTY_RESPONSE" in error for error in result.report.errors)
    assert gate.calls == 1


async def test_persistent_empty_response_is_E_EMPTY_RESPONSE_and_degrades_once():
    model = _ScriptedModel([_empty(), _empty()])
    gate = _Gate()
    result = await _runner(model, gate=gate).run("kael", 3)

    assert model.budgets == [MAX_DECISION_TOKENS, MAX_DECISION_TOKENS * 2]
    assert result.report.degraded is True
    assert result.report.fallback_reason == ErrorCode.E_EMPTY_RESPONSE.value
    assert [a.error_code for a in result.report.rejected_attempts] == [
        ErrorCode.E_EMPTY_RESPONSE.value
    ]
    assert result.report.attempts == 2
    assert gate.calls == 0


# -- A8: the repair message is actionable -------------------------------------


async def test_repair_prompt_names_the_pointer_and_the_action_fields():
    """Two different actions: the pointer and the field list both come from the payload/models."""
    wait_bad = _wait(rationale=None, action_rationale=None)
    speak_bad = _speak("Barris, oddaj dług.")
    speak_bad["rationale"] = "mówię"
    speak_bad["action"].pop("dialogue")

    wait_model = _ScriptedModel([wait_bad, _wait()])
    await _runner(wait_model).run("kael", 3)
    speak_model = _ScriptedModel([speak_bad, _speak("Barris, oddaj dług.")])
    await _runner(speak_model).run("kael", 3)

    wait_repair = wait_model.messages[1][-1]["content"]
    speak_repair = speak_model.messages[1][-1]["content"]

    assert "pointer: action.WAIT.rationale" in wait_repair
    assert "fields of WAIT: " in wait_repair
    for field in WaitAction.model_fields:
        assert field in wait_repair
    assert f"fields of WAIT: {', '.join(action_field_names('WAIT'))}" in wait_repair

    assert "pointer: action.SPEAK_TO.dialogue" in speak_repair
    assert (
        "fields of SPEAK_TO: dialogue, introduces_as, rationale, target_agent_id, tone, type"
        in speak_repair
    )
    assert "fields of WAIT" not in speak_repair
    # The field list is the model's own, not a hardcoded copy.
    assert action_field_names("WAIT") == tuple(sorted(WaitAction.model_fields))
    assert "dialogue" in action_field_names("SPEAK_TO")


# -- A9: the repeat-dialogue gate ---------------------------------------------


async def test_exact_repeat_within_window_is_rejected():
    model = _ScriptedModel(
        [
            _speak("Barris, oddaj dług do ticka pięćdziesiątego."),
            _speak("Barris, oddaj dług do ticka pięćdziesiątego."),
            _speak("Barris, słyszysz mnie?"),
        ]
    )
    gate = _Gate()
    runner = _runner(model, gate=gate)

    first = await runner.run("kael", 3)
    second = await runner.run("kael", 5)

    assert first.report.rejected_attempts == ()
    assert second.report.attempts == 2
    assert second.report.degraded is False
    assert [a.error_code for a in second.report.rejected_attempts] == [
        ErrorCode.E_REPEATED_DIALOGUE.value
    ]
    assert second.report.repetitions_blocked == 1
    assert second.decision is not None
    assert second.decision.action.dialogue == "Barris, słyszysz mnie?"
    assert gate.calls == 2


async def test_normalised_repeat_is_rejected():
    """Case and punctuation do not make a line new: ``Barris, dość`` == ``barris dość!``."""
    model = _ScriptedModel(
        [
            _speak("Barris, dość."),
            _speak("barris dość!"),
            _speak("Barris, wyznacz termin."),
        ]
    )
    runner = _runner(model)

    await runner.run("kael", 3)
    second = await runner.run("kael", 4)

    assert normalise_dialogue("Barris, dość.") == normalise_dialogue("barris dość!")
    assert second.report.rejected_attempts[0].error_code == (ErrorCode.E_REPEATED_DIALOGUE.value)
    assert second.report.repetitions_blocked == 1
    assert second.decision is not None
    assert second.decision.action.dialogue == "Barris, wyznacz termin."


async def test_near_duplicate_of_the_agents_own_utterance_is_rejected():
    """The similarity threshold is a pinned constant, not a guess: below it, the line passes."""
    original = "Barris, oddaj dług do ticka pięćdziesiątego, bo inaczej kończymy rozmowę."
    near = "Barris, oddaj dług do ticka pięćdziesiątego, bo inaczej kończymy tę rozmowę."
    assert DIALOGUE_SIMILARITY_THRESHOLD == 0.65
    model = _ScriptedModel([_speak(original), _speak(near), _speak("Inna zupełnie linia.")])
    runner = _runner(model)

    await runner.run("kael", 3)
    second = await runner.run("kael", 4)

    assert second.report.attempts == 2
    assert second.report.repetitions_blocked == 1
    assert second.decision is not None
    assert second.decision.action.dialogue == "Inna zupełnie linia."


async def test_different_dialogue_passes():
    model = _ScriptedModel([_speak("Barris, oddaj dług."), _speak("Barris, wyznacz termin.")])
    runner = _runner(model)

    first = await runner.run("kael", 3)
    second = await runner.run("kael", 4)

    assert first.report.repetitions_blocked == 0
    assert second.report.repetitions_blocked == 0
    assert second.report.rejected_attempts == ()
    assert second.report.attempts == 1


async def test_repeat_outside_the_window_passes():
    """The window is 18 ticks (D50/D21-a); a repeat after it is a new decision, not a loop."""
    model = _ScriptedModel([_speak("Barris, oddaj dług."), _speak("Barris, oddaj dług.")])
    runner = _runner(model)

    await runner.run("kael", 3)
    later = await runner.run("kael", 22)  # gap 19 > 18, outside the window

    assert later.report.rejected_attempts == ()
    assert later.report.attempts == 1
    assert later.report.repetitions_blocked == 0


async def test_repeat_counts_as_one_rejection_and_can_recover():
    """A blocked line is one rejection with the normal repair budget, then recovery on attempt 2."""
    repeated = "Barris, oddaj dług."
    model = _ScriptedModel([_speak(repeated), _speak(repeated), _speak("Barris, termin minął.")])
    gate = _Gate()
    runner = _runner(model, gate=gate)

    await runner.run("kael", 3)
    result = await runner.run("kael", 4)

    # Exactly one rejection for the blocked attempt, no duplicate record.
    assert [a.error_code for a in result.report.rejected_attempts] == [
        ErrorCode.E_REPEATED_DIALOGUE.value
    ]
    assert result.report.attempts == 2
    assert result.report.repetitions_blocked == 1
    assert result.report.degraded is False
    assert result.decision is not None
    assert gate.calls == 2
    # The rejected line did not replace the reference; the accepted line did.
    assert runner._last_said["kael"] == (4, "Barris, termin minął.")


async def test_persistent_repeat_degrades_without_committing():
    """A model that cannot say anything new exhausts the normal budget and degrades once."""
    repeated = "Barris, oddaj dług."
    model = _ScriptedModel([_speak(repeated)] + [_speak(repeated) for _ in range(MAX_ATTEMPTS)])
    gate = _Gate()
    runner = _runner(model, gate=gate)

    await runner.run("kael", 3)
    result = await runner.run("kael", 4)

    assert result.report.degraded is True
    assert result.report.fallback_reason.split(":", 1)[0] == (ErrorCode.E_REPEATED_DIALOGUE.value)
    assert result.report.repetitions_blocked == MAX_ATTEMPTS
    assert len(result.report.rejected_attempts) == MAX_ATTEMPTS
    assert gate.calls == 1


def test_repeat_rejections_do_not_change_the_digest():
    """The counter is diagnostics: two turns differing only in it hash identically."""
    clean = AgentTurnReport(
        agent_id="kael", action_type="SPEAK_TO", attempts=2, repetitions_blocked=0
    )
    blocked = clean.model_copy(update={"repetitions_blocked": 3})
    assert _tick(clean).deterministic_digest() == _tick(blocked).deterministic_digest()


def test_repeat_rejection_is_recorded_like_any_other_rejection():
    """The block is visible in the rejection record, not only in the counter."""
    rejection = RejectedAttempt(
        attempt=1,
        error_code=ErrorCode.E_REPEATED_DIALOGUE.value,
        error_detail="repeated dialogue within 18 ticks: Barris, oddaj dług.",
        payload_source="normalised",
    )
    report = AgentTurnReport(
        agent_id="kael",
        action_type="SPEAK_TO",
        attempts=2,
        rejected_attempts=(rejection,),
        repetitions_blocked=1,
    )
    assert report.rejected_attempts[0].error_code == "E_REPEATED_DIALOGUE"
    assert report.repetitions_blocked == 1
