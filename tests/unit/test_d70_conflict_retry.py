"""D70 R-a/R-b: in-turn regenerate on REGENERATE conflicts + rejection detail (unit tests).

Covers the turn-level mechanism without Neo4j: fresh-snapshot regeneration, the one-retry cap,
the digest-excluded ``conflict_retry`` counter, no retry for ``REJECT``-policy refusals, and the
R-b rejection record naming guard/node/expected/actual.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import pytest

from socius_engine.domain import (
    AgentTurnReport,
    ConflictPolicy,
    ErrorCode,
    RejectedAttempt,
    TickReport,
    TurnRejected,
)
from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode
from socius_engine.inference import InferenceOutcome
from socius_engine.orchestrator.context_builder import BuiltContext
from socius_engine.orchestrator.turn import PreparedTurn, TurnRunner

VALID_WAIT = json.dumps(
    {
        "action": {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"},
        "rationale": "obserwuje",
    },
    ensure_ascii=False,
)


def _built(ctx: GraphContext) -> BuiltContext:
    return BuiltContext(
        text=f"CTX v{ctx.graph_version}",
        tokens=4,
        truncated=False,
        prompt_hash="0" * 64,
    )


class _Repo:
    def __init__(self) -> None:
        self.retrieves = 0
        self.graph_version = 1

    async def open_tasks(self, *_a: Any, **_kw: Any) -> list[dict[str, Any]]:
        return []

    async def recent_events(self, *_a: Any, **_kw: Any) -> list[dict[str, Any]]:
        return []

    async def routes(self) -> list[Any]:
        return []


class _Retriever:
    def __init__(self, repo: _Repo) -> None:
        self.repository = repo

    async def retrieve(self, agent_key: str, tick: int, **_kw: Any) -> GraphContext:
        self.repository.retrieves += 1
        ctx = GraphContext(
            root_key=agent_key,
            tick=tick,
            depth=2,
            graph_version=self.repository.graph_version,
            nodes=(
                GraphNode(
                    key="kael", label="Agent", props={"name": "Kael", "visibility": "PUBLIC"}
                ),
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
        # Each fresh snapshot observes the next committed version, like a live graph.
        self.repository.graph_version += 1
        return ctx


class _RecordingInference:
    def __init__(self) -> None:
        self.messages: list[list[dict[str, str]]] = []

    async def probe(self) -> Any:
        return SimpleNamespace(
            model="mock",
            supports_json_schema=True,
            supports_json_object=True,
            supports_grammar=False,
        )

    async def generate(
        self,
        messages: list[dict[str, str]],
        **_kw: Any,
    ) -> InferenceOutcome:
        self.messages.append([dict(m) for m in messages])
        return InferenceOutcome(content=VALID_WAIT, attempts=1)


class _Gatekeeper:
    """Scripted commit outcomes: each entry is either ``None`` (commit) or a TurnRejected."""

    def __init__(self, outcomes: list[TurnRejected | None]) -> None:
        self._outcomes = list(outcomes)
        self.calls: list[tuple[int, str]] = []
        self.successes = 0

    async def commit_turn(
        self,
        ctx: GraphContext,
        decision: Any,
        **_kw: Any,
    ) -> Any:
        self.calls.append((ctx.graph_version, decision.action.type))
        outcome = self._outcomes.pop(0) if self._outcomes else None
        if outcome is not None:
            raise outcome
        self.successes += 1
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


def _runner(
    outcomes: list[TurnRejected | None],
) -> tuple[TurnRunner, _Repo, _RecordingInference, _Gatekeeper]:
    repo = _Repo()
    inference = _RecordingInference()
    gatekeeper = _Gatekeeper(outcomes)
    runner = TurnRunner(
        retriever=_Retriever(repo),
        inference=inference,  # type: ignore[arg-type]
        gatekeeper=gatekeeper,  # type: ignore[arg-type]
        executor=_Executor(),  # type: ignore[arg-type]
        context_renderer=_built,
        session_id="d70-unit",
    )
    return runner, repo, inference, gatekeeper


async def _turn(runner: TurnRunner) -> Any:
    prepared = await runner.prepare("kael", 0)
    return await runner.run_prepared(prepared)


def _stale(expected: int, actual: int) -> TurnRejected:
    return TurnRejected(
        ErrorCode.E_STALE_SNAPSHOT,
        policy=ConflictPolicy.REGENERATE,
        expected=expected,
        actual=actual,
        guard="G3",
        node="graph_version",
    )


@pytest.mark.asyncio
async def test_regenerate_conflict_retries_with_fresh_snapshot_and_succeeds():
    runner, repo, inference, gatekeeper = _runner([_stale(1, 2), None])
    result = await _turn(runner)
    report = result.report
    assert report.degraded is False
    assert report.conflict_retry == 1
    assert gatekeeper.successes == 1
    assert len(gatekeeper.calls) == 2
    # Two prepares: the original and the fresh-snapshot regeneration (versions 1 -> 2).
    assert repo.retrieves == 2
    assert [ctx_version for ctx_version, _ in gatekeeper.calls] == [1, 2]
    # The retry prompt carries the refreshed context and the refusal detail as a repair note.
    assert len(inference.messages) == 2
    retry_prompt = inference.messages[1][-1]["content"]
    assert "CTX v2" in retry_prompt
    assert "guard=G3" in retry_prompt
    assert "node=graph_version" in retry_prompt
    assert "expected=1" in retry_prompt
    assert "actual=2" in retry_prompt
    assert "REPAIR" in retry_prompt
    # No double write: the conflict did not commit, only the retry did.
    assert gatekeeper.successes == 1
    assert result.graph_version_after == 3


@pytest.mark.asyncio
async def test_conflict_retry_records_rb_detail_and_keeps_it_digest_neutral():
    runner, _repo, _inference, _gatekeeper = _runner([_stale(4, 9), None])
    result = await _turn(runner)
    conflict_records = [
        r for r in result.report.rejected_attempts if r.error_code == "E_STALE_SNAPSHOT"
    ]
    assert len(conflict_records) == 1
    detail = conflict_records[0].error_detail
    assert "guard=G3" in detail
    assert "node=graph_version" in detail
    assert "expected=4" in detail
    assert "actual=9" in detail
    assert detail != "gatekeeper rejected the turn"


@pytest.mark.asyncio
async def test_regenerate_conflict_retry_is_capped_and_degrades_once():
    runner, repo, inference, gatekeeper = _runner([_stale(1, 2), _stale(2, 3)])
    result = await _turn(runner)
    report = result.report
    assert report.degraded is True
    assert report.fallback_reason == "E_STALE_SNAPSHOT"
    assert report.conflict_retry == 1
    assert len(gatekeeper.calls) == 2
    assert gatekeeper.successes == 0
    assert repo.retrieves == 2
    assert len(inference.messages) == 2
    assert sum(1 for r in report.rejected_attempts if r.error_code == "E_STALE_SNAPSHOT") == 2


@pytest.mark.asyncio
async def test_reject_policy_refusal_is_never_retried():
    unmet = TurnRejected(
        ErrorCode.E_TASK_REQUIREMENT_UNMET,
        policy=ConflictPolicy.REJECT,
        guard="delivery_guard",
        node="t_seed_herbs",
    )
    runner, repo, inference, gatekeeper = _runner([unmet, None])
    result = await _turn(runner)
    report = result.report
    assert report.degraded is True
    assert report.fallback_reason == "E_TASK_REQUIREMENT_UNMET"
    assert report.conflict_retry == 0
    assert len(gatekeeper.calls) == 1
    assert repo.retrieves == 1
    assert len(inference.messages) == 1
    detail = report.rejected_attempts[-1].error_detail
    assert "guard=delivery_guard" in detail
    assert "node=t_seed_herbs" in detail


@pytest.mark.asyncio
async def test_no_conflict_turn_leaves_conflict_retry_zero_and_digest_unchanged():
    runner, _repo, _inference, _gatekeeper = _runner([None])
    result = await _turn(runner)
    assert result.report.degraded is False
    assert result.report.conflict_retry == 0

    plain = TickReport(
        session_id="d",
        tick_id=0,
        status="COMMIT",
        rng_seed=1,
        graph_version_before=0,
        graph_version_after=1,
        agents=(AgentTurnReport(agent_id="kael", action_type="WAIT"),),
        trace_id="t",
        started_at=datetime.now(UTC),
        finished_at=datetime.now(UTC),
    )
    with_conflict = plain.model_copy(
        update={
            "agents": (
                AgentTurnReport(
                    agent_id="kael",
                    action_type="WAIT",
                    conflict_retry=1,
                    rejected_attempts=(
                        RejectedAttempt(
                            attempt=1,
                            error_code="E_STALE_SNAPSHOT",
                            error_detail="guard=G3 node=graph_version expected=0 actual=1",
                        ),
                    ),
                ),
            )
        }
    )
    assert plain.deterministic_digest() == with_conflict.deterministic_digest()


@pytest.mark.asyncio
async def test_retry_does_not_reuse_the_uncommitted_speech_reference():
    """A regenerated SPEAK_TO proposal is checked against the pre-turn reference, not itself."""
    state = {"said": 0}

    payload_speech = json.dumps(
        {
            "action": {
                "type": "SPEAK_TO",
                "target_agent_id": "a:barris",
                "dialogue": "Dobry wieczór.",
                "rationale": "rozmawia",
            },
            "rationale": "rozmawia",
        },
        ensure_ascii=False,
    )

    class _SpeechInference:
        async def probe(self) -> Any:
            return SimpleNamespace(
                model="mock",
                supports_json_schema=True,
                supports_json_object=True,
                supports_grammar=False,
            )

        async def generate(self, messages: list[dict[str, str]], **_kw: Any) -> InferenceOutcome:
            state["said"] += 1
            return InferenceOutcome(content=payload_speech, attempts=1)

    repo = _Repo()
    gatekeeper = _Gatekeeper([_stale(1, 2), None])
    runner = TurnRunner(
        retriever=_Retriever(repo),
        inference=_SpeechInference(),  # type: ignore[arg-type]
        gatekeeper=gatekeeper,  # type: ignore[arg-type]
        executor=_Executor(),  # type: ignore[arg-type]
        context_renderer=_built,
        session_id="d70-unit-speech",
    )
    prepared: PreparedTurn = await runner.prepare("kael", 0)
    result = await runner.run_prepared(prepared)
    # The same line is allowed on the regenerated proposal: the uncommitted first pass did not
    # become the repeat reference, so the turn recovers instead of degrading as a repeat.
    assert result.report.degraded is False
    assert result.report.conflict_retry == 1
    assert state["said"] == 2
