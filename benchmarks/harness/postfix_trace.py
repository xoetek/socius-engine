#!/usr/bin/env python3
"""Record the deterministic post-fix trace for the residual `rationale` diagnostic.

The historical 80-tick arm B trace predates the `error_detail` fix, so its
`rejected_attempts[].error_detail` says only `Field required`. This script drives the real
`TickEngine`/`TurnRunner` path with a `MockInference` that first omits the top-level `rationale`
field and then repairs it, and writes the resulting `TickReport` to
`benchmarks/evidence/postfix-rationale/trace.jsonl`. The trace therefore carries
`error_detail = "Field required [rationale]"` at the path the contract names.

Deterministic and provider-free: no network, no Neo4j.

Usage: uv run python benchmarks/harness/postfix_trace.py
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from socius_engine.graph.snapshot import GraphContext, GraphNode
from socius_engine.inference import MockInference
from socius_engine.orchestrator import ActionExecutor, EventQueue, TickEngine, TurnRunner
from socius_engine.simulation import NullAdapter
from socius_engine.telemetry import TraceWriter

OUT = Path("benchmarks/evidence/postfix-rationale/trace.jsonl")
SESSION = "postfix:rationale"


class _Repo:
    async def open_tasks(self, *_args: Any, **_kwargs: Any) -> list[Any]:
        return []

    async def recent_events(self, *_args: Any, **_kwargs: Any) -> list[Any]:
        return []


class _Retriever:
    def __init__(self, ctx: GraphContext) -> None:
        self.repository = _Repo()
        self._ctx = ctx

    async def retrieve(self, *_args: Any, **_kwargs: Any) -> GraphContext:
        return self._ctx


class _Gate:
    async def commit_turn(self, ctx: Any, decision: Any, **_kwargs: Any) -> Any:
        return SimpleNamespace(
            outcome=SimpleNamespace(replayed=False, turn_id="postfix-turn", graph_version_after=1)
        )


def _payload(rationale: str | None) -> str:
    payload: dict[str, Any] = {
        "schema_version": "1.0",
        "decision_id": "00000000-0000-4000-8000-000000000000",
        "session_id": SESSION,
        "tick_id": 0,
        "agent_id": "kael",
        "context_id": "00000000-0000-4000-8000-000000000001",
        "action": {"type": "WAIT", "duration_ticks": 1, "rationale": "czeka"},
    }
    if rationale is not None:
        payload["rationale"] = rationale
    return json.dumps(payload)


async def main() -> None:
    ctx = GraphContext(
        root_key="kael",
        tick=0,
        depth=2,
        graph_version=0,
        nodes=(GraphNode(key="kael", label="Agent", props={"name": "Kael"}),),
        edges=(),
    )
    runner = TurnRunner(
        retriever=_Retriever(ctx),
        inference=MockInference([_payload(None), _payload("czeka")]),
        gatekeeper=_Gate(),  # type: ignore[arg-type]
        executor=ActionExecutor(),
        session_id=SESSION,
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.unlink(missing_ok=True)
    trace = TraceWriter(OUT)
    adapter = NullAdapter()
    await adapter.initialize_world({}, seed=42)
    engine = TickEngine(
        adapter=adapter,
        event_queue=EventQueue(),
        trace=trace,
        session_seed=42,
        agents=["kael"],
        session_id=SESSION,
        turn_runner=runner,
    )
    report = await engine.run_tick(0)
    trace.close()
    turn = report.agents[0]
    print(
        json.dumps(
            {
                "trace": str(OUT),
                "ticks": 1,
                "degraded": report.degraded,
                "rejected": [
                    {"code": attempt.error_code, "detail": attempt.error_detail}
                    for attempt in turn.rejected_attempts
                ],
            },
            indent=1,
        )
    )


if __name__ == "__main__":
    asyncio.run(main())
