#!/usr/bin/env python3
"""X1 — external-provider pilot (optional, post-submission experiment).

Runs a small number of ticks against a remote OpenAI-compatible provider (DeepSeek by default) to
obtain a *remote* latency datapoint and a constrained-validity / repair-rate measurement that the
local environment could not produce (no GPU, no local server).

This does **not** verify WN_02 (VRAM) and does **not** replace the local WN_01 reference. Results
are written to a clearly separated directory and are never merged into the local baseline rows.

Usage:
    uv run python benchmarks/harness/external_pilot.py --ticks 5 --out benchmarks/results/external
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import statistics
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

logging.disable(logging.WARNING)

from socius_engine.config import get_settings  # noqa: E402
from socius_engine.domain import ObservationEvent, WorldFixture  # noqa: E402
from socius_engine.graph import GraphRAGRetriever, GraphRepository, MigrationRunner, load_fixture  # noqa: E402
from socius_engine.graph.maintenance import reset_world  # noqa: E402
from socius_engine.graph.writer import Writer  # noqa: E402
from socius_engine.inference import InferenceClient  # noqa: E402
from socius_engine.orchestrator import (  # noqa: E402
    ActionExecutor,
    ContextBuilder,
    EventQueue,
    TickEngine,
    TransactionGatekeeper,
    TurnRunner,
)
from socius_engine.simulation import ScriptedAdapter  # noqa: E402
from socius_engine.telemetry import TraceWriter  # noqa: E402

AGENTS = ("kael", "barris", "marta")
WORLD = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"


def _git(*args: str) -> str:
    try:
        return subprocess.run(
            ["git", *args], capture_output=True, text=True, check=False
        ).stdout.strip()
    except OSError:
        return ""


async def _run(ticks: int, out: Path, pause_s: float = 2.0) -> int:
    from neo4j import AsyncGraphDatabase
    from testcontainers.neo4j import Neo4jContainer

    s = get_settings()
    if s.llm_api_key is None:
        raise SystemExit("LLM_API_KEY is not set in .env")
    model = InferenceClient(
        s.llm_base_url,
        s.llm_model_alias,
        api_key=s.llm_api_key.get_secret_value(),
        timeout_ms=max(s.llm_timeout_ms, 60_000),
        max_retries=s.llm_max_retries,
        seed=s.llm_seed,
        ttft_deadline_ms=max(s.ttft_budget_ms, 30_000),
        allow_remote=True,
    )
    caps = await model.probe()
    print(
        f"provider={caps.provider} model={caps.model} "
        f"json_schema={caps.supports_json_schema} json_object={caps.supports_json_object} "
        f"grammar={caps.supports_grammar}",
        flush=True,
    )

    out.mkdir(parents=True, exist_ok=True)
    with Neo4jContainer("neo4j:5.26-community", password="testpass") as container:
        driver = AsyncGraphDatabase.driver(
            container.get_connection_url(), auth=("neo4j", "testpass")
        )
        await MigrationRunner(driver).apply()
        await reset_world(driver)
        fixture = WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))
        await load_fixture(driver, fixture)

        repo = GraphRepository(driver)
        writer = Writer(driver)
        runner = TurnRunner(
            retriever=GraphRAGRetriever(repo),
            inference=model,
            gatekeeper=TransactionGatekeeper(repo, writer),
            executor=ActionExecutor(),
            context_builder=ContextBuilder(budget_tokens=s.max_context_tokens),
            session_id="pilot",
        )
        adapter = ScriptedAdapter()
        await adapter.initialize_world({}, seed=42)
        queue = EventQueue()
        for tick in range(ticks):
            for actor in ("marta", *(("kael",) if tick % 2 == 0 else ("barris",))):
                queue.ingest(
                    ObservationEvent(
                        event_id=uuid4(),
                        session_id="pilot",
                        tick_id=tick,
                        occurred_at=datetime.now(UTC),
                        kind="AGENT_SPEECH",
                        source="adapter",
                        actor_id=actor,
                    )
                )
        trace = TraceWriter(out / "pilot-trace.jsonl")
        engine = TickEngine(
            adapter=adapter,
            event_queue=queue,
            trace=trace,
            session_seed=42,
            agents=list(AGENTS),
            session_id="pilot",
            repository=repo,
            writer=writer,
            turn_runner=runner,
        )
        started = time.perf_counter()
        reports = []
        for tick in range(ticks):
            # remote providers rate-limit; pace the pilot so 429s do not masquerade as failures
            if tick:
                await asyncio.sleep(pause_s)
            reports.append(await engine.run_tick(tick))
        wall = time.perf_counter() - started
        trace.close()
        await driver.close()
        await model.close()

    turns = [a for r in reports for a in r.agents]
    attempts = [a.attempts for a in turns]
    degraded = [a for a in turns if a.degraded]
    result = {
        "commit": _git("rev-parse", "HEAD"),
        "dirty": bool(_git("status", "--porcelain", "--", ".", ":(exclude)benchmarks")),
        "timestamp": datetime.now(UTC).isoformat(),
        "provider": caps.provider,
        "endpoint": s.llm_base_url,
        "model": caps.model,
        "capabilities": {
            "json_schema": caps.supports_json_schema,
            "json_object": caps.supports_json_object,
            "grammar": caps.supports_grammar,
        },
        "ticks": ticks,
        "turns": len(turns),
        "degraded": len(degraded),
        "repair_rate": round(sum(1 for a in attempts if a > 1) / max(1, len(attempts)), 4),
        "attempts_mean": round(statistics.fmean(attempts), 3) if attempts else 0.0,
        "context_tokens_mean": round(statistics.fmean([a.context_tokens for a in turns]), 1)
        if turns
        else 0.0,
        "wall_s": round(wall, 2),
        "pause_s": pause_s,
        "hardware": "remote",
        "note": "remote datapoint only; does not verify WN_01 locally nor WN_02 (VRAM)",
    }
    (out / "pilot.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(json.dumps(result, indent=1), flush=True)
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ticks", type=int, default=5)
    parser.add_argument("--out", default="benchmarks/results/external")
    parser.add_argument("--pause", type=float, default=2.0, help="Seconds between ticks.")
    args = parser.parse_args()
    raise SystemExit(asyncio.run(_run(args.ticks, Path(args.out), args.pause)))


if __name__ == "__main__":
    main()
