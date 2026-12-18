#!/usr/bin/env python3
"""Reproducible scale measurement (M6-T3).

Runs the scale profile against a throwaway Neo4j and prints one JSON row per configuration.
The inference backend is the deterministic mock: this measures **orchestration + graph** cost,
not model latency. Pass ``--real-provider`` to run against ``LLM_BASE_URL`` instead.

Usage:
    uv run python benchmarks/harness/scale.py --agents 200,1000 --passes 10,100 --out benchmarks/scale.json
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

logging.disable(logging.WARNING)

from socius_engine.domain import ObservationEvent  # noqa: E402
from socius_engine.graph import GraphRAGRetriever, GraphRepository, MigrationRunner, load_fixture  # noqa: E402
from socius_engine.graph.writer import Writer  # noqa: E402
from socius_engine.inference import MockInference  # noqa: E402
from socius_engine.orchestrator import (  # noqa: E402
    ActionExecutor,
    BatchCoordinator,
    ContextBuilder,
    EventQueue,
    TickEngine,
    TransactionGatekeeper,
    TurnRunner,
)
from socius_engine.simulation import NullAdapter  # noqa: E402
from socius_engine.simulation.worldgen import generate_fixture  # noqa: E402
from socius_engine.telemetry import TraceWriter  # noqa: E402

DECISION = json.dumps(
    {
        "schema_version": "1.0",
        "decision_id": "00000000-0000-4000-8000-000000000001",
        "session_id": "bench",
        "tick_id": 0,
        "agent_id": "x",
        "context_id": "00000000-0000-4000-8000-000000000002",
        "action": {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"},
        "rationale": "obserwuje",
    }
)


def _git(*args: str) -> str:
    import subprocess

    try:
        return subprocess.run(
            ["git", *args], capture_output=True, text=True, check=False
        ).stdout.strip()
    except OSError:
        return ""


def _stamp() -> tuple[str, bool]:
    dirt = bool(
        _git("status", "--porcelain", "--", ".", ":(exclude)benchmarks", ":(exclude)traces")
    )
    return _git("rev-parse", "HEAD") or "unknown", dirt


async def _measure(
    driver, agents: int, passes: int, *, batch_size: int, cognitive_budget: int
) -> dict:
    fixture = generate_fixture(agents, seed=42, cognitive_ratio=0.05)
    t0 = time.perf_counter()
    await load_fixture(driver, fixture)
    seed_s = time.perf_counter() - t0

    repo = GraphRepository(driver)
    writer = Writer(driver)
    runner = TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=MockInference([DECISION] * (agents * passes + 16)),
        gatekeeper=TransactionGatekeeper(repo, writer),
        executor=ActionExecutor(),
        context_builder=ContextBuilder(budget_tokens=1200),
        session_id="bench",
    )
    keys = [a.key for a in fixture.agents]
    queue = EventQueue()
    chunk = max(1, int(len(keys) * 0.05))  # ~5% of the village is involved each tick
    for tick in range(passes):
        for i in range(chunk):
            queue.ingest(
                ObservationEvent(
                    event_id=uuid4(),
                    session_id="bench",
                    tick_id=tick,
                    occurred_at=datetime.now(UTC),
                    kind="AGENT_SPEECH",
                    source="adapter",
                    actor_id=keys[(tick * chunk + i) % len(keys)],
                )
            )

    env = NullAdapter()
    trace = TraceWriter(Path("/tmp") / f"bench-{agents}-{passes}.jsonl")
    engine = TickEngine(
        adapter=env,
        event_queue=queue,
        trace=trace,
        session_seed=42,
        agents=keys,
        session_id="bench",
        repository=repo,
        writer=writer,
        turn_runner=runner,
        batcher=BatchCoordinator(runner.inference, batch_size=batch_size),
    )
    await env.initialize_world({}, seed=42)

    t0 = time.perf_counter()
    reports = await engine.run(0, passes)
    wall = time.perf_counter() - t0
    trace.close()

    active = sum(r.cognitive_active for r in reports)
    ticks = [r.tick_duration_ms for r in reports]
    commit, dirty = _stamp()
    return {
        "commit": commit,
        "dirty": dirty,
        "agents": agents,
        "passes": passes,
        "wall_s": round(wall, 2),
        "seed_load_s": round(seed_s, 2),
        "active_turns": active,
        "agent_ticks": agents * passes,
        "active_ratio": round(active / max(1, agents * passes), 4),
        "calls_per_tick": round(active / max(1, passes), 1),
        "p50_tick_ms": sorted(ticks)[len(ticks) // 2],
        "p95_tick_ms": sorted(ticks)[min(len(ticks) - 1, int(0.95 * len(ticks)))],
        "degraded": sum(1 for r in reports for a in r.agents if a.degraded),
        "batch_ids_seen": len(reports[-1].batch_ids) if reports else 0,
    }


async def _run(args: argparse.Namespace) -> list[dict]:
    from neo4j import AsyncGraphDatabase
    from testcontainers.neo4j import Neo4jContainer

    rows: list[dict] = []
    with Neo4jContainer("neo4j:5.26-community", password="testpass") as container:
        driver = AsyncGraphDatabase.driver(
            container.get_connection_url(), auth=("neo4j", "testpass")
        )
        await MigrationRunner(driver).apply()
        for agents in args.agents:
            for passes in args.passes:
                row = await _measure(
                    driver,
                    agents,
                    passes,
                    batch_size=args.batch_size,
                    cognitive_budget=args.cognitive_budget,
                )
                rows.append(row)
                print(json.dumps(row), flush=True)
        await driver.close()
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agents", default="200,1000", help="comma-separated agent counts")
    parser.add_argument("--passes", default="10,100", help="comma-separated pass counts")
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--cognitive-budget", type=int, default=160)
    parser.add_argument("--out", default="", help="write the JSON rows here")
    parser.add_argument("--real-provider", action="store_true", help="(future) use LLM_BASE_URL")
    args = parser.parse_args()
    args.agents = [int(a) for a in args.agents.split(",")]
    args.passes = [int(p) for p in args.passes.split(",")]
    if args.real_provider:
        raise SystemExit("--real-provider is not wired yet (M8 benchmarks)")

    rows = asyncio.run(_run(args))
    if args.out:
        path = Path(args.out)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(rows, indent=1), encoding="utf-8")
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
