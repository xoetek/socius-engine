"""D70 R-a/R-b integration on real Neo4j: in-turn regenerate on commit conflicts.

Two agents prepare from the same snapshot; the second commit hits the G3 graph-version guard,
regenerates from a fresh snapshot once and commits once (no double write). With a second
conflict injected after the fresh snapshot the retry is exhausted and the turn degrades once.
The per-node CAS path records the guard/node/expected/actual detail carried into TurnRejected.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from socius_engine.domain import ConflictPolicy, ErrorCode, RejectedAttempt, TurnRejected
from socius_engine.graph import GraphRAGRetriever, GraphRepository
from socius_engine.graph.snapshot import LockToken
from socius_engine.graph.writer import Writer
from socius_engine.inference import MockInference
from socius_engine.orchestrator import (
    ActionExecutor,
    ContextBuilder,
    TransactionGatekeeper,
    TurnRunner,
)

SESSION = "d70"


def _wait(agent: str, tick: int = 0) -> str:
    return json.dumps(
        {
            "schema_version": "1.0",
            "decision_id": "00000000-0000-4000-8000-000000000001",
            "session_id": SESSION,
            "tick_id": tick,
            "agent_id": agent,
            "context_id": "00000000-0000-4000-8000-000000000002",
            "action": {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"},
            "rationale": "obserwuje",
        },
        ensure_ascii=False,
    )


def _drop(agent: str, item: str) -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "decision_id": "00000000-0000-4000-8000-000000000001",
        "session_id": SESSION,
        "tick_id": 0,
        "agent_id": agent,
        "context_id": "00000000-0000-4000-8000-000000000002",
        "action": {
            "type": "INTERACT_WITH",
            "target_object_id": item,
            "verb": "DROP",
            "rationale": "upuszczam",
        },
        "rationale": "upuszczam",
    }


def _runner(driver: Any, responses: list[str]) -> TurnRunner:
    repo = GraphRepository(driver)
    return TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=MockInference(responses),
        gatekeeper=TransactionGatekeeper(repo, Writer(driver)),
        executor=ActionExecutor(),
        context_builder=ContextBuilder(budget_tokens=2000),
        session_id=SESSION,
    )


async def _scalar(driver: Any, query: str, **params: object) -> Any:
    async with driver.session() as session:
        record = await (await session.run(query, **params)).single()
    assert record is not None, query
    return record[0]


async def test_two_agent_contention_is_regenerated_into_one_commit(seeded) -> None:
    runner_a = _runner(seeded, [_wait("kael")])
    runner_b = _runner(seeded, [_wait("barris"), _wait("barris")])
    prepared_a = await runner_a.prepare("kael", 0)
    prepared_b = await runner_b.prepare("barris", 0)
    assert prepared_a.ctx.graph_version == prepared_b.ctx.graph_version == 0

    result_a = await runner_a.run_prepared(prepared_a)
    assert result_a.report.degraded is False, result_a.report.errors
    assert result_a.graph_version_after == 1

    # B was prepared from graph_version 0; A's commit moved it to 1 -> G3 refusal -> regenerate.
    result_b = await runner_b.run_prepared(prepared_b)
    report_b = result_b.report
    assert report_b.degraded is False, report_b.errors
    assert report_b.conflict_retry == 1
    assert result_b.graph_version_after == 2
    conflicts = [r for r in report_b.rejected_attempts if r.error_code == "E_STALE_SNAPSHOT"]
    assert len(conflicts) == 1
    detail = conflicts[0].error_detail
    assert "guard=G3" in detail
    assert "node=graph_version" in detail
    assert "expected=0" in detail
    assert "actual=1" in detail
    # D62-D2: the same tuple is structured on the rejection diagnostics for aggregation.
    assert conflicts[0].guard == "G3"
    assert conflicts[0].node == "graph_version"
    assert conflicts[0].expected == 0
    assert conflicts[0].actual == 1
    # No double write: one audit row for barris, one Event, graph_version bumped twice in total.
    assert await _scalar(seeded, "MATCH (a:_TurnAudit {agent_key:'barris'}) RETURN count(a)") == 1
    assert await _scalar(seeded, "MATCH (a:_TurnAudit) RETURN count(a)") == 2
    assert await _scalar(seeded, "MATCH (w:_WorldState {key:'world'}) RETURN w.graph_version") == 2


async def test_retry_exhausted_degrades_once(seeded) -> None:
    runner = _runner(seeded, [_wait("barris"), _wait("barris")])
    original_prepare = runner.prepare
    prepares = {"count": 0}

    async def prepare_with_competing_commit(agent_id: str, tick_id: int, **kwargs: Any) -> Any:
        prepared = await original_prepare(agent_id, tick_id, **kwargs)
        prepares["count"] += 1
        if prepares["count"] == 2:
            # The fresh snapshot is invalidated before the retry commits, forcing a second G3
            # refusal; R-a must NOT retry a second time.
            competitor = _runner(seeded, [_wait("marta")])
            competitor_prepared = await competitor.prepare("marta", 0)
            competitor_result = await competitor.run_prepared(competitor_prepared)
            assert competitor_result.report.degraded is False
        return prepared

    runner.prepare = prepare_with_competing_commit  # type: ignore[method-assign]

    prepared_b = await runner.prepare("barris", 0)
    assert prepares["count"] == 1
    # First commit: kael wins graph_version 0 -> 1.
    kael = await _runner(seeded, [_wait("kael")]).run("kael", 0)
    assert kael.report.degraded is False
    result = await runner.run_prepared(prepared_b)
    report = result.report
    assert prepares["count"] == 2
    assert report.degraded is True
    assert report.fallback_reason == "E_STALE_SNAPSHOT"
    assert report.conflict_retry == 1
    conflicts = [r for r in report.rejected_attempts if r.error_code == "E_STALE_SNAPSHOT"]
    assert len(conflicts) == 2
    assert "expected=0" in conflicts[0].error_detail
    assert "expected=1" in conflicts[1].error_detail
    assert "actual=1" in conflicts[0].error_detail
    assert "actual=2" in conflicts[1].error_detail
    assert [(c.guard, c.node, c.expected, c.actual) for c in conflicts] == [
        ("G3", "graph_version", 0, 1),
        ("G3", "graph_version", 1, 2),
    ]
    # barris wrote nothing; kael and marta each wrote once.
    assert await _scalar(seeded, "MATCH (a:_TurnAudit {agent_key:'barris'}) RETURN count(a)") == 0
    assert await _scalar(seeded, "MATCH (a:_TurnAudit) RETURN count(a)") == 2
    assert await _scalar(seeded, "MATCH (w:_WorldState {key:'world'}) RETURN w.graph_version") == 2


async def test_per_node_cas_conflict_carries_guard_node_expected_actual(seeded) -> None:
    repo = GraphRepository(seeded)
    retriever = GraphRAGRetriever(repo)
    ctx = await retriever.retrieve("barris", 0, depth=2, allowed_visibility=("PUBLIC",))
    tokens = dict(ctx.lock_tokens)
    assert "Item:i_noz" in tokens, sorted(tokens)
    tokens["Item:i_noz"] = LockToken(version=999, updated_tick=0, writer_turn_id=None)
    stale_ctx = ctx.model_copy(update={"lock_tokens": tokens})

    from socius_engine.domain import AgentDecision

    decision = AgentDecision.model_validate(_drop("barris", "i:i_noz"))
    gatekeeper = TransactionGatekeeper(repo, Writer(seeded))
    with pytest.raises(TurnRejected) as exc_info:
        await gatekeeper.commit_turn(stale_ctx, decision, strict_graph_version=True)
    exc = exc_info.value
    assert exc.code is ErrorCode.E_STALE_SNAPSHOT
    assert exc.policy is ConflictPolicy.REGENERATE
    assert exc.guard == "node_cas"
    assert exc.node == "i_noz"
    assert exc.expected == 999
    assert isinstance(exc.actual, int) and exc.actual != 999

    # turn.py records the same detail on a REJECT refusion without retrying (R-b, digest-neutral).
    rejected = RejectedAttempt(
        attempt=1,
        error_code=exc.code.value,
        error_detail=(
            f"guard={exc.guard} node={exc.node} expected={exc.expected} actual={exc.actual}"
        ),
    )
    assert rejected.error_detail.startswith("guard=node_cas node=i_noz expected=999 actual=")
