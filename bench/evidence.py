#!/usr/bin/env python3
"""Deterministic 50-tick evidence (M7-T4).

Runs the reference (scripted) scenario N times with the same seed and mock inference, then asserts
that every tick's ``deterministic_digest()`` and every dispatch payload are byte-identical across
runs. Artefacts are written to a **tracked** path (``benchmarks/evidence/``).

Usage:
    uv run python bench/evidence.py --ticks 50 --seed 42 --runs 3 --out benchmarks/evidence
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

logging.disable(logging.WARNING)

from socius_engine.domain import ObservationEvent, WorldFixture  # noqa: E402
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
from socius_engine.telemetry import TraceWriter  # noqa: E402

AGENTS = ("kael", "barris", "marta")
WORLD = Path(__file__).resolve().parents[1] / "world" / "demo_v1.json"


def _decision(agent: str, speak: bool) -> str:
    action = (
        {
            "type": "SPEAK_TO",
            "target_agent_id": "a:barris" if agent != "barris" else "a:kael",
            "dialogue": "Dobry wieczór.",
            "rationale": "wita",
        }
        if speak
        else {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"}
    )
    return json.dumps(
        {
            "schema_version": "1.0",
            "decision_id": "00000000-0000-4000-8000-000000000001",
            "session_id": "evidence",
            "tick_id": 0,
            "agent_id": agent,
            "context_id": "00000000-0000-4000-8000-000000000002",
            "action": action,
            "dialogue": action.get("dialogue"),
            "rationale": action["rationale"],
        },
        ensure_ascii=False,
    )


def _script(ticks: int) -> list[str]:
    out: list[str] = []
    for tick in range(ticks):
        for index, agent in enumerate(AGENTS):
            out.append(_decision(agent, speak=(index + tick) % 3 == 0))
    return out


def _strip_volatile(command: dict) -> dict:
    command.pop("issued_at", None)
    return command


async def _one_run(driver, ticks: int, seed: int, trace_path: Path) -> dict:
    async with driver.session() as session:
        await session.run("MATCH (n) DETACH DELETE n")
    fixture = WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))
    await load_fixture(driver, fixture)

    repo = GraphRepository(driver)
    writer = Writer(driver)
    runner = TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=MockInference(_script(ticks)),
        gatekeeper=TransactionGatekeeper(repo, writer),
        executor=ActionExecutor(),
        context_builder=ContextBuilder(budget_tokens=1200),
        session_id="evidence",
    )
    queue = EventQueue()
    for tick in range(ticks):
        for index, agent in enumerate(AGENTS):
            # a deterministic event stream: one agent is "involved" each tick
            if index == tick % len(AGENTS):
                queue.ingest(
                    ObservationEvent(
                        event_id=uuid4(),
                        session_id="evidence",
                        tick_id=tick,
                        occurred_at=datetime.now(UTC),
                        kind="AGENT_SPEECH",
                        source="adapter",
                        actor_id=agent,
                    )
                )

    trace = TraceWriter(trace_path)
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=queue,
        trace=trace,
        session_seed=seed,
        agents=list(AGENTS),
        session_id="evidence",
        repository=repo,
        writer=writer,
        turn_runner=runner,
        batcher=BatchCoordinator(runner.inference, batch_size=8),
    )
    await engine.adapter.initialize_world({}, seed=seed)
    reports = await engine.run(0, ticks)
    trace.close()

    checks: list[dict] = []
    for name in ("C01_dangling_refs", "C05_location_cardinality", "C12_visibility_null"):
        rows = await repo.run_check(name)
        checks.append({"check": name, "violations": len(rows)})

    return {
        "digests": [r.deterministic_digest() for r in reports],
        # ``issued_at`` is wall-clock audit metadata (not simulation state); it is excluded from
        # the digest and from the payload comparison, exactly like the trace digest does.
        "commands": [
            [_strip_volatile(c.model_dump(mode="json")) for c in r.commands] for r in reports
        ],
        "degraded": sum(1 for r in reports for a in r.agents if a.degraded),
        "consistency": checks,
        "graph_version_after": reports[-1].graph_version_after,
    }


async def _run(args: argparse.Namespace) -> int:
    from neo4j import AsyncGraphDatabase
    from testcontainers.neo4j import Neo4jContainer

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    runs: list[dict] = []
    with Neo4jContainer("neo4j:5.26-community", password="testpass") as container:
        driver = AsyncGraphDatabase.driver(
            container.get_connection_url(), auth=("neo4j", "testpass")
        )
        await MigrationRunner(driver).apply()
        for index in range(args.runs):
            trace_path = out / f"run-{index + 1}/trace.jsonl"
            trace_path.parent.mkdir(parents=True, exist_ok=True)
            result = await _one_run(driver, args.ticks, args.seed, trace_path)
            runs.append(result)
            print(
                f"run {index + 1}: {args.ticks} ticks, degraded={result['degraded']}, "
                f"graph_version={result['graph_version_after']}",
                flush=True,
            )
        await driver.close()

    digests_match = all(run["digests"] == runs[0]["digests"] for run in runs)
    commands_match = all(run["commands"] == runs[0]["commands"] for run in runs)
    violations = sum(item["violations"] for run in runs for item in run["consistency"])
    summary = {
        "ticks": args.ticks,
        "seed": args.seed,
        "runs": args.runs,
        "digests_match": digests_match,
        "commands_match": commands_match,
        "consistency_violations": violations,
        "degraded": [run["degraded"] for run in runs],
        "graph_version_after": [run["graph_version_after"] for run in runs],
        "tick_digests": runs[0]["digests"],
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "tick_digests"}, indent=1))

    ok = digests_match and commands_match and violations == 0
    print("EVIDENCE OK" if ok else "EVIDENCE MISMATCH")
    return 0 if ok else 1


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ticks", type=int, default=50)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--out", default="benchmarks/evidence")
    args = parser.parse_args()
    raise SystemExit(asyncio.run(_run(args)))


if __name__ == "__main__":
    main()
