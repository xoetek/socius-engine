"""D43: invalid ``memory_proposals`` are dropped and recorded, not turn-fatal.

Acceptance evidence for the D43 decisions M1–M5:

* A1 — drop-eligible proposals are skipped at mapping time while the base action still commits;
* A2 — ``TRUTH_FACT`` stays a whole-turn refusal (grammar/schema level);
* A3 — the schema tells the truth: ``predicate`` is a permissive non-empty string naming
  ``KNOWS_ABOUT`` as the only writable predicate, and the ``json_object`` hint still pins it;
* A4 — dropped-proposal telemetry is recorded, serialised in the trace, and digest-neutral;
* A5 — a commit-time ``TurnRejected`` report carries ``rejected_attempts``, ``events_*`` and a
  prior ``transport_cause``.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

import pytest

from socius_engine.domain import (
    AgentDecision,
    AgentTurnReport,
    ErrorCode,
    MemoryProposal,
    MemoryProposalKind,
    ObservationEvent,
    TickReport,
    WaitAction,
    WriteOutcome,
)
from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode
from socius_engine.inference import (
    InferenceCapabilities,
    InferenceClientError,
    InferenceOutcome,
    MockInference,
    RetryableError,
)
from socius_engine.orchestrator import (
    ContextBuilder,
    TurnRunner,
    to_validated_actions,
)
from socius_engine.orchestrator.gatekeeper import TransactionGatekeeper

_CONTEXT_ID = "00000000-0000-4000-8000-0000000000d3"


class _Repo:
    async def open_tasks(self, *_a: Any, **_k: Any) -> list[Any]:
        return []

    async def recent_events(self, *_a: Any, **_k: Any) -> list[Any]:
        return []


class _Retriever:
    def __init__(self, ctx: GraphContext) -> None:
        self.repository = _Repo()
        self._ctx = ctx

    async def retrieve(self, *_a: Any, **_k: Any) -> GraphContext:
        return self._ctx


class _Exec:
    def to_command(self, decision: AgentDecision, *, commit_tx_id: str, graph_version: int) -> Any:
        return {"decision_id": str(decision.decision_id), "graph_version": graph_version}


class _StubWriter:
    """Records the mapped ``ValidatedTurn`` instead of touching Neo4j."""

    def __init__(self) -> None:
        self.turns: list[Any] = []

    async def commit_turn(
        self,
        turn: Any,
        *,
        lease_owner: str = "",
        lease_ttl_ticks: int = 0,
        decision_id: str = "",
    ) -> WriteOutcome:
        self.turns.append(turn)
        return WriteOutcome(
            turn_id=turn.turn_id,
            graph_version_after=turn.graph_version + 1,
            events_created=len(turn.actions),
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
                key="rynek", label="Location", props={"name": "Rynek", "visibility": "PUBLIC"}
            ),
            GraphNode(
                key="karczma", label="Location", props={"name": "Karczma", "visibility": "PUBLIC"}
            ),
            GraphNode(key="noz", label="Item", props={"name": "Nóż", "visibility": "PUBLIC"}),
            GraphNode(
                key="f_target",
                label="Fact",
                props={"statement": "cel", "visibility": "PUBLIC"},
            ),
            GraphNode(
                key="f_seed_debt",
                label="Fact",
                props={"statement": "dług", "visibility": "PUBLIC"},
            ),
            GraphNode(
                key="e_seed_02",
                label="Event",
                props={"summary": "obserwacja", "visibility": "PUBLIC"},
            ),
        ),
        edges=(
            GraphEdge(type="LOCATED_IN", source="kael", target="karczma", props={}),
            GraphEdge(type="CONNECTS", source="karczma", target="rynek", props={"travel_ticks": 2}),
        ),
    )


def _proposal(**overrides: Any) -> MemoryProposal:
    data: dict[str, Any] = {
        "proposal_id": uuid4(),
        "kind": MemoryProposalKind.BELIEF,
        "predicate": "KNOWS_ABOUT",
        "target_id": "f_target",
        "statement": "Kael coś wie",
        "confidence": 0.8,
        "evidence_event_id": "f_seed_debt",
    }
    data.update(overrides)
    return MemoryProposal(**data)


def _raw_proposal(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "proposal_id": str(uuid4()),
        "kind": "BELIEF",
        "predicate": "KNOWS_ABOUT",
        "target_id": "f_target",
        "statement": "Kael coś wie",
        "confidence": 0.8,
        "evidence_event_id": "f_seed_debt",
    }
    data.update(overrides)
    return data


def _decision(proposals: tuple[MemoryProposal, ...] = ()) -> AgentDecision:
    return AgentDecision(
        decision_id=uuid4(),
        session_id="s",
        tick_id=3,
        agent_id="kael",
        context_id=uuid4(),
        action=WaitAction(type="WAIT", duration_ticks=1, rationale="czekam"),
        memory_proposals=proposals,
        rationale="czekam",
    )


class _ScriptedModel:
    def __init__(self, script: list[Any]) -> None:
        self._script = list(script)

    async def probe(self) -> InferenceCapabilities:
        return InferenceCapabilities(provider="mock", supports_json_schema=True)

    async def generate(
        self, messages: list[Any], *, max_tokens: int | None = None, **_kw: Any
    ) -> InferenceOutcome:
        item = self._script.pop(0) if self._script else InferenceOutcome(content="{}", attempts=1)
        if isinstance(item, BaseException):
            raise item
        if isinstance(item, dict):
            return InferenceOutcome(content=json.dumps(item), attempts=1, finish_reason="stop")
        return item


def _runner(
    inference: Any,
    *,
    writer: _StubWriter | None = None,
    context_builder: ContextBuilder | None = None,
) -> tuple[TurnRunner, _StubWriter]:
    stub = writer or _StubWriter()
    gate = TransactionGatekeeper(object(), stub)  # type: ignore[arg-type]
    runner = TurnRunner(
        retriever=_Retriever(_ctx()),  # type: ignore[arg-type]
        inference=inference,
        gatekeeper=gate,
        executor=_Exec(),  # type: ignore[arg-type]
        context_builder=context_builder,
        session_id="s",
    )
    return runner, stub


def _move_payload(proposals: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "action": {"type": "MOVE_TO", "target_location_id": "l:rynek", "rationale": "idę"},
        "rationale": "bo tak",
        "memory_proposals": proposals,
    }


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


# -- A1: drop-eligible proposals are dropped, base action commits -------------


@pytest.mark.parametrize(
    ("overrides", "code"),
    [
        ({"predicate": "FEELS_ABOUT"}, ErrorCode.E_PREDICATE_NOT_ALLOWED),
        ({"target_id": "f_missing"}, ErrorCode.E_REF_UNKNOWN_NODE),
        ({"evidence_event_id": "f_missing"}, ErrorCode.E_REF_UNKNOWN_NODE),
    ],
)
async def test_turn_runner_commits_action_and_drops_invalid_proposal(
    overrides: dict[str, Any], code: ErrorCode
) -> None:
    proposal = _raw_proposal(**overrides)
    runner, writer = _runner(_ScriptedModel([_move_payload([proposal])]))

    result = await runner.run("kael", 3)

    assert result.report.degraded is False, result.report.errors
    assert result.decision is not None
    assert result.report.dropped_proposals == 1
    assert result.report.dropped_proposal_reasons == {code.value: 1}
    assert len(writer.turns) == 1
    assert [action.kind for action in writer.turns[0].actions] == ["move"]


def test_two_proposals_map_one_knows_about_and_record_one_drop() -> None:
    valid = _proposal(target_id="f_target", evidence_event_id="f_seed_debt")
    invalid = _proposal(target_id="f_missing", evidence_event_id="f_seed_debt")
    drops: list[tuple[int, str]] = []

    actions = to_validated_actions(_decision((valid, invalid)), ctx=_ctx(), dropped=drops)

    assert [action.kind for action in actions] == ["idle", "knows_about"]
    assert actions[1].params["target_key"] == "f_target"
    assert drops == [(1, ErrorCode.E_REF_UNKNOWN_NODE.value)]


# -- A2: TRUTH_FACT stays a whole-turn refusal --------------------------------


async def test_truth_fact_degrades_through_turn_runner_validation() -> None:
    payload = {
        "action": {"type": "WAIT", "duration_ticks": 1, "rationale": "czekam"},
        "rationale": "czekam",
        "memory_proposals": [_raw_proposal(kind="TRUTH_FACT", evidence_event_id="e_seed_02")],
    }
    runner, writer = _runner(_ScriptedModel([payload, payload, payload]))

    result = await runner.run("kael", 3)

    assert result.report.degraded is True
    assert result.decision is None
    assert result.report.attempts == 3
    assert ErrorCode.E_TRUTH_FACT_FORBIDDEN.value in (result.report.fallback_reason or "")
    assert any(ErrorCode.E_TRUTH_FACT_FORBIDDEN.value in error for error in result.report.errors)
    assert writer.turns == []


# -- A3: the schema tells the truth -------------------------------------------


def test_memory_proposal_predicate_is_permissive_and_described() -> None:
    assert _proposal(predicate="FEELS_ABOUT").predicate == "FEELS_ABOUT"
    assert _proposal(predicate="WHATEVER").predicate == "WHATEVER"

    schema = MemoryProposal.model_json_schema()
    predicate = schema["properties"]["predicate"]
    assert "enum" not in predicate
    assert "const" not in predicate
    assert "KNOWS_ABOUT" in predicate["description"]
    assert "FEELS_ABOUT" not in json.dumps(predicate)

    decision_predicate = AgentDecision.model_json_schema(mode="validation")["$defs"][
        "MemoryProposal"
    ]["properties"]["predicate"]
    assert "enum" not in decision_predicate
    assert "const" not in decision_predicate
    assert "KNOWS_ABOUT" in decision_predicate["description"]


class _JsonObjectOnly(MockInference):
    async def probe(self) -> InferenceCapabilities:
        return InferenceCapabilities(
            provider="openai_compatible", supports_json_object=True, supports_json_schema=False
        )


async def test_json_object_hint_pins_the_single_writable_predicate() -> None:
    runner = TurnRunner(
        retriever=object(),  # type: ignore[arg-type]
        inference=_JsonObjectOnly(),
        gatekeeper=object(),  # type: ignore[arg-type]
        executor=object(),  # type: ignore[arg-type]
        session_id="s",
    )
    hint = await runner._structured_hint()
    assert 'predicate tylko "KNOWS_ABOUT"' in hint
    assert "max 4" in hint
    assert "evidence_event_id" in hint
    assert "f_.../e_..." in hint
    assert "UUID" in hint


# -- A4: telemetry is recorded and digest-neutral -----------------------------


async def test_dropped_proposal_telemetry_is_recorded_and_digest_neutral() -> None:
    proposal = _raw_proposal(predicate="FEELS_ABOUT")
    runner, _ = _runner(_ScriptedModel([_move_payload([proposal])]))

    result = await runner.run("kael", 3)
    report = result.report

    assert report.dropped_proposals == 1
    assert report.dropped_proposal_reasons == {ErrorCode.E_PREDICATE_NOT_ALLOWED.value: 1}

    dumped = _tick(report).model_dump(mode="json")["agents"][0]
    assert dumped["dropped_proposals"] == 1
    assert dumped["dropped_proposal_reasons"] == {ErrorCode.E_PREDICATE_NOT_ALLOWED.value: 1}

    stripped = report.model_copy(update={"dropped_proposals": 0, "dropped_proposal_reasons": {}})
    assert _tick(report).deterministic_digest() == _tick(stripped).deterministic_digest()


# -- A5: commit-time TurnRejected reports are complete ------------------------


def _observation(agent: str, index: int) -> ObservationEvent:
    return ObservationEvent(
        event_id=uuid4(),
        session_id="s",
        tick_id=3,
        occurred_at=datetime.now(UTC),
        kind="AGENT_SPEECH",
        source="adapter",
        actor_id=agent,
        payload={"summary": f"zdarzenie {index}"},
    )


async def test_commit_time_rejection_report_carries_attempts_events_and_cause() -> None:
    empty = InferenceClientError(
        "inference failed after 3 attempts",
        attempts=3,
        cause=RetryableError("empty response (retryable HTTP 429)"),
    )
    give = {
        "action": {
            "type": "INTERACT_WITH",
            "target_object_id": "i:noz",
            "verb": "GIVE",
            "rationale": "daję nóż",
        },
        "rationale": "daję nóż",
    }
    runner, writer = _runner(
        _ScriptedModel([empty, give]),
        context_builder=ContextBuilder(budget_tokens=1),
    )
    prepared = await runner.prepare(
        "kael", 3, observations=[_observation("kael", i) for i in range(6)]
    )
    assert prepared.events_dropped > 0

    result = await runner.run_prepared(prepared)
    report = result.report

    assert report.degraded is True
    assert report.fallback_reason == ErrorCode.E_REF_UNKNOWN_AGENT.value
    assert report.rejected_attempts
    assert report.rejected_attempts[-1].error_code == ErrorCode.E_REF_UNKNOWN_AGENT.value
    assert report.events_kept == prepared.events_kept
    assert report.events_dropped == prepared.events_dropped
    assert report.events_dropped > 0
    assert report.transport_cause is not None
    assert "RetryableError" in report.transport_cause
    assert "429" in report.transport_cause
    assert writer.turns == []
