"""M2 acceptance: a 10-tick no-op loop is deterministic (same seed → identical digests)."""

from __future__ import annotations

import json

from socius_engine.orchestrator import EventQueue, TickEngine
from socius_engine.simulation import NullAdapter
from socius_engine.telemetry import TraceWriter


async def _run(tmp_path, seed: int = 42) -> list[str]:
    env = NullAdapter()
    queue = EventQueue()
    trace = TraceWriter(tmp_path / "trace.jsonl")
    engine = TickEngine(
        adapter=env,
        event_queue=queue,
        trace=trace,
        session_seed=seed,
        agents=["kael", "barris", "marta"],
        session_id=f"run:{seed}",
    )
    await env.initialize_world({}, seed=seed)
    reports = await engine.run(0, 10)
    trace.close()
    return [r.deterministic_digest() for r in reports]


async def test_noop_loop_deterministic(tmp_path):
    assert await _run(tmp_path, seed=42) == await _run(tmp_path, seed=42)


async def test_different_seed_differs(tmp_path):
    assert await _run(tmp_path, seed=42) != await _run(tmp_path, seed=43)


async def test_trace_is_valid_jsonl_with_ten_ticks(tmp_path):
    await _run(tmp_path, seed=42)
    lines = (tmp_path / "trace.jsonl").read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 10
    records = [json.loads(line) for line in lines]
    assert [r["tick_id"] for r in records] == list(range(10))
    assert all(r["status"] == "COMMIT" for r in records)
    assert all(r["cognitive_active"] == 3 for r in records)
