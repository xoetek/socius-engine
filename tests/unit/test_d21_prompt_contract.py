"""D21: the prompt advertises ``rationale`` exactly once (T1/T2).

Each test is the acceptance evidence for one row of `docs/engineering/TASKS.md`:

* A1 — ``_structured_hint`` names the JSON key ``rationale`` once, on the decision envelope;
* A2 — every action shape still lists the fields its model requires and no ``rationale``;
* A3 — the D20 hoist (action -> decision) still works, so an action-only ``rationale`` validates;
* A3 — a payload with ``rationale`` nowhere is still rejected with ``E_SCHEMA_MISSING_FIELD``.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from types import SimpleNamespace
from typing import Any

from socius_engine.domain import ErrorCode
from socius_engine.graph.snapshot import GraphContext, GraphNode
from socius_engine.inference import InferenceCapabilities, InferenceOutcome, MockInference
from socius_engine.orchestrator.turn import (
    SYSTEM_PROMPT,
    TurnRunner,
    normalise_action_envelope,
)

# The closed set of action shapes and the fields each action model requires (D21-T1.3).
_EXPECTED_ACTION_KEYS: dict[str, set[str]] = {
    "WAIT": {"type", "duration_ticks"},
    "MOVE_TO": {"type", "target_location_id"},
    "SPEAK_TO": {"type", "target_agent_id", "dialogue", "tone", "introduces_as"},
    "INTERACT_WITH": {"type", "target_object_id", "verb"},
    "BEGIN_TASK": {"type", "task_id"},
    "COMPLETE_TASK": {"type", "task_id", "outcome"},
    "PAY_GOLD": {"type", "target_agent_id", "amount"},
    "PROPOSE_PARTNERSHIP": {"type", "target_agent_id"},
    "ACCEPT_PARTNERSHIP": {"type", "target_agent_id"},
    "DECLINE_PARTNERSHIP": {"type", "target_agent_id"},
}


# -- minimal orchestrator seams (same pattern as tests/unit/test_d20_repair.py) -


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
    """Scripted provider surface: an ``InferenceOutcome`` or an exception per attempt."""

    def __init__(self, script: list[Any]) -> None:
        self._script = list(script)
        self.messages: list[list[Mapping[str, str]]] = []

    async def probe(self):
        return InferenceCapabilities(provider="mock", supports_json_schema=True)

    async def generate(self, messages, *, max_tokens=None, **_kw):
        self.messages.append(list(messages))
        item = self._script.pop(0) if self._script else InferenceOutcome(content="{}", attempts=1)
        if isinstance(item, BaseException):
            raise item
        if isinstance(item, dict):
            return InferenceOutcome(content=json.dumps(item), attempts=1, finish_reason="stop")
        return item


class _JsonObjectOnly(MockInference):
    """A ``json_object``-only provider: the hint is the only place it can learn the contract."""

    async def probe(self):
        return InferenceCapabilities(
            provider="openai_compatible", supports_json_object=True, supports_json_schema=False
        )


def _hint_runner() -> TurnRunner:
    return TurnRunner(
        retriever=object(),  # type: ignore[arg-type] - only the hint is exercised here
        inference=_JsonObjectOnly(),
        gatekeeper=object(),  # type: ignore[arg-type]
        executor=object(),  # type: ignore[arg-type]
        session_id="s",
    )


def _action_examples(hint: str) -> dict[str, dict[str, Any]]:
    """Parse the six ``LABEL: {...}`` example lines out of the hint block."""
    examples: dict[str, dict[str, Any]] = {}
    for line in hint.splitlines():
        for label in _EXPECTED_ACTION_KEYS:
            prefix = f"{label}: "
            if line.startswith(prefix):
                parsed = json.loads(line[len(prefix) :])
                assert isinstance(parsed, dict), line
                examples[label] = parsed
    return examples


# -- A1: one ``rationale`` key, on the decision envelope -----------------------


async def test_hint_advertises_rationale_once():
    hint = await _hint_runner()._structured_hint()
    assert hint, "a json_object-only provider must get the contract hint"

    assembled = SYSTEM_PROMPT + hint
    assert assembled.count('"rationale":') == 1

    rationale_lines = [line for line in assembled.splitlines() if '"rationale":' in line]
    assert len(rationale_lines) == 1
    # the single occurrence is the decision-level field on the envelope line
    envelope_line = rationale_lines[0]
    assert '"schema_version"' in envelope_line
    assert '"action":<AKCJA>' in envelope_line


# -- A2: every action shape keeps its required fields --------------------------


async def test_hint_lists_every_action_field():
    hint = await _hint_runner()._structured_hint()
    examples = _action_examples(hint)

    assert set(examples) == set(_EXPECTED_ACTION_KEYS)
    for label, expected_keys in _EXPECTED_ACTION_KEYS.items():
        assert set(examples[label]) == expected_keys, label
        assert "rationale" not in examples[label], label


# -- A3: the D20 hoist still works, nothing is relaxed -------------------------


async def test_action_only_rationale_still_validates():
    payload = {"action": {"type": "WAIT", "duration_ticks": 1, "rationale": "czekam"}}
    cleaned, _histogram = normalise_action_envelope(payload)
    assert cleaned["rationale"] == "czekam"

    gate = _Gate()
    result = await _runner(_ScriptedModel([payload]), gate=gate).run("kael", 3)

    assert result.report.attempts == 1
    assert result.report.rejected_attempts == ()
    assert result.decision is not None
    assert result.decision.rationale == "czekam"
    assert result.report.hoisted_key_histogram == {"rationale": 1}
    assert gate.calls == 1


async def test_missing_rationale_everywhere_is_still_rejected():
    payload = {"action": {"type": "WAIT", "duration_ticks": 1}}
    gate = _Gate()
    result = await _runner(_ScriptedModel([payload, payload, payload]), gate=gate).run("kael", 3)

    assert result.decision is None
    assert result.report.degraded is True
    assert gate.calls == 0
    first = result.report.rejected_attempts[0]
    assert first.error_code == ErrorCode.E_SCHEMA_MISSING_FIELD.value
    assert "rationale" in first.error_detail
    assert result.report.hoisted_keys == 0
