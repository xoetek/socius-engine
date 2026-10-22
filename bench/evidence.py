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
from socius_engine.orchestrator import (  # noqa: E402
    ActionExecutor,
    BatchCoordinator,
    ContextBuilder,
    EventQueue,
    TickEngine,
    TransactionGatekeeper,
    TurnRunner,
)
from socius_engine.simulation import ScriptedAdapter  # noqa: E402
from socius_engine.telemetry import TraceWriter  # noqa: E402

AGENTS = ("kael", "barris", "marta")
WORLD = Path(__file__).resolve().parents[1] / "world" / "demo_v1.json"


def _strip_volatile(command: dict) -> dict:
    """``issued_at`` is wall-clock audit metadata, not simulation state (also excluded from the digest)."""
    command.pop("issued_at", None)
    return command


class ScriptedInference:
    """Deterministic, context-aware fake model for the evidence run.

    It parses the tick from the rendered context header and the agent from the ``AGENT a:<key>``
    line, so it returns a decision that is valid *for that agent's slice* — no ordering assumptions,
    no repaired turns. The action mix is deliberate: speech, a task lifecycle and movement.
    """

    def __init__(self) -> None:
        self.calls = 0
        self.actions: list[str] = []

    async def generate(self, messages, *, json_schema=None, seed=0, **kwargs):
        from socius_engine.inference import InferenceOutcome

        self.calls += 1
        text = str(messages[-1]["content"])
        tick = int(text.split("t=", 1)[1].split(" ", 1)[0]) if "t=" in text else 0
        agent = ""
        for line in text.splitlines():
            if line.startswith("AGENT a:"):
                agent = line.split("a:", 1)[1].split("|", 1)[0]
                break
        action = self._action(agent, tick)
        self.actions.append(str(action.get("type")))
        payload = {
            "schema_version": "1.0",
            "decision_id": "00000000-0000-4000-8000-000000000001",
            "session_id": "evidence",
            "tick_id": tick,
            "agent_id": agent,
            "context_id": "00000000-0000-4000-8000-000000000002",
            "action": action,
            "dialogue": action.get("dialogue"),
            "task_ref": (
                {"task_id": action["task_id"], "title": "zadanie", "status": "open"}
                if action.get("task_id")
                else None
            ),
            "rationale": action["rationale"],
        }
        return InferenceOutcome(content=json.dumps(payload, ensure_ascii=False), attempts=1)

    @staticmethod
    def _action(agent: str, tick: int) -> dict:
        # Task lifecycle on the tasks the demo assigns to Marta (open -> in_progress -> done).
        if agent == "marta" and tick == 0:
            return {"type": "BEGIN_TASK", "task_id": "t_seed_herbs", "rationale": "zaczyna pracę"}
        if agent == "marta" and tick == 1:
            return {
                "type": "COMPLETE_TASK",
                "task_id": "t_seed_herbs",
                "outcome": "SUCCESS",
                "rationale": "dostarczyła zioła",
            }
        # Movement: Kael walks to the market and back (both locations are in his slice at depth 2).
        if agent == "kael" and tick == 2:
            return {"type": "MOVE_TO", "target_location_id": "l:karczma", "rationale": "wraca"}
        # Speech: only to agents that exist in the speaker's own ego slice.
        targets = {"kael": "a:barris", "barris": "a:kael"}
        if agent in targets and tick % 2 == 0:
            return {
                "type": "SPEAK_TO",
                "target_agent_id": targets[agent],
                "dialogue": "Dobry wieczór." if agent == "kael" else "Oddam, jak będę miał.",
                "rationale": "rozmawia",
            }
        return {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"}


async def _one_run(driver, ticks: int, seed: int, trace_path: Path) -> dict:
    model = ScriptedInference()
    async with driver.session() as session:
        await session.run("MATCH (n) DETACH DELETE n")
    fixture = WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))
    await load_fixture(driver, fixture)

    repo = GraphRepository(driver)
    writer = Writer(driver)
    runner = TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=model,
        gatekeeper=TransactionGatekeeper(repo, writer),
        executor=ActionExecutor(),
        context_builder=ContextBuilder(budget_tokens=1200),
        session_id="evidence",
    )
    adapter = ScriptedAdapter()
    await adapter.initialize_world({}, seed=seed)

    queue = EventQueue()
    for tick in range(ticks):
        # The reference world emits its scripted events (rumour at 10, debt due at 20, …) plus a
        # deterministic "involved" rotation, so activation sees a realistic event stream.
        external = await adapter.drain_external_events(tick)
        actors = [str(event["agent_id"]) for event in external]
        actors.append("kael" if tick % 2 == 0 else "barris")
        if tick in (0, 1):
            actors.append("marta")  # her task lifecycle runs on these two ticks
        for actor in dict.fromkeys(actors):
            queue.ingest(
                ObservationEvent(
                    event_id=uuid4(),
                    session_id="evidence",
                    tick_id=tick,
                    occurred_at=datetime.now(UTC),
                    kind="AGENT_SPEECH",
                    source="adapter",
                    actor_id=actor,
                )
            )

    trace = TraceWriter(trace_path)
    engine = TickEngine(
        adapter=adapter,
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
    reports = await engine.run(0, ticks)
    trace.close()

    checks: list[dict] = []
    for name in ("C01_dangling_refs", "C05_location_cardinality", "C12_visibility_null"):
        rows = await repo.run_check(name)
        checks.append({"check": name, "violations": len(rows)})

    counts: dict[str, int] = {}
    for action in model.actions:
        counts[action] = counts.get(action, 0) + 1

    return {
        "actions": counts,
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
    actions = runs[0]["actions"]
    action_mix_ok = (
        actions.get("SPEAK_TO", 0) > 0
        and actions.get("BEGIN_TASK", 0) > 0
        and actions.get("COMPLETE_TASK", 0) > 0
    )
    summary = {
        "ticks": args.ticks,
        "seed": args.seed,
        "runs": args.runs,
        "digests_match": digests_match,
        "commands_match": commands_match,
        "consistency_violations": violations,
        "degraded": [run["degraded"] for run in runs],
        "graph_version_after": [run["graph_version_after"] for run in runs],
        "actions": runs[0]["actions"],
        "action_mix_ok": action_mix_ok,
        "tick_digests": runs[0]["digests"],
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "tick_digests"}, indent=1))

    ok = (
        digests_match
        and commands_match
        and violations == 0
        and action_mix_ok
        and not any(run["degraded"] for run in runs)
    )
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
