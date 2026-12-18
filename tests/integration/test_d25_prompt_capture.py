"""D25-A7: `--capture-prompts` is invisible to the trace, the digest and the replay contract.

The D25 gate changes no behaviour. T4 adds an opt-in prompt capture, so this test runs the same
scripted ticks twice — capture off, then capture on — against a freshly seeded graph each time, and
requires the tick digests to be identical. It also proves that the prompt text exists only in the
sidecar: no line of the trace may contain it.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from neo4j import AsyncGraphDatabase

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from benchmarks.harness.prompt_capture import PromptCapture

from socius_engine.domain import WorldFixture
from socius_engine.graph import (
    GraphRAGRetriever,
    GraphRepository,
    MigrationRunner,
    load_fixture,
)
from socius_engine.graph.writer import Writer
from socius_engine.inference import MockInference
from socius_engine.orchestrator import (
    ActionExecutor,
    ContextBuilder,
    EventQueue,
    TickEngine,
    TransactionGatekeeper,
    TurnRunner,
)
from socius_engine.simulation import NullAdapter
from socius_engine.telemetry import TraceWriter

WORLD = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"
AGENTS = ["kael", "barris", "marta"]
TICKS = 4


def _decision(agent: str, tick: int) -> str:
    return json.dumps(
        {
            "schema_version": "1.0",
            "decision_id": f"00000000-0000-4000-8000-{tick:012d}",
            "session_id": "d25",
            "tick_id": tick,
            "agent_id": agent,
            "context_id": f"00000000-0000-4000-9000-{tick:012d}",
            "action": {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"},
            "rationale": "obserwuje",
        },
        ensure_ascii=False,
    )


async def _fresh(driver) -> None:
    async with driver.session() as session:
        await session.run("MATCH (n) DETACH DELETE n")
    await MigrationRunner(driver).apply()
    fixture = WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))
    await load_fixture(driver, fixture)


def _activate_all(queue, tick: int = 0) -> None:
    """Give every agent an event so activation marks them ACTIVE (M6-T1 signals)."""
    import uuid
    from datetime import UTC, datetime

    from socius_engine.domain import ObservationEvent

    for agent in AGENTS:
        queue.ingest(
            ObservationEvent(
                event_id=uuid.uuid4(),
                session_id="d25",
                tick_id=tick,
                occurred_at=datetime.now(UTC),
                kind="AGENT_SPEECH",
                source="adapter",
                actor_id=agent,
            )
        )


async def _run(driver, out: Path, capture: PromptCapture | None):
    repo = GraphRepository(driver)
    inference = MockInference([_decision(agent, tick) for tick in range(TICKS) for agent in AGENTS])
    wired = capture.wrap(inference, role="s1") if capture is not None else inference
    runner = TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=wired,
        gatekeeper=TransactionGatekeeper(repo, Writer(driver)),
        executor=ActionExecutor(),
        context_builder=ContextBuilder(budget_tokens=1200),
        session_id="d25",
    )
    queue = EventQueue()
    _activate_all(queue)
    trace = TraceWriter(out / "trace.jsonl")
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=queue,
        trace=trace,
        session_seed=42,
        agents=AGENTS,
        session_id="d25",
        repository=repo,
        writer=Writer(driver),
        turn_runner=runner,
    )
    await engine.adapter.initialize_world({}, seed=42)
    reports = await engine.run(0, TICKS)
    trace.close()
    return reports


@pytest.mark.asyncio
async def test_prompt_capture_does_not_change_the_tick_digest(neo4j_container, tmp_path):
    """A7: capture off and capture on produce identical `deterministic_digest()` per tick."""
    driver = AsyncGraphDatabase.driver(
        neo4j_container.get_connection_url(), auth=("neo4j", "testpass")
    )
    try:
        await _fresh(driver)
        off = await _run(driver, tmp_path / "off", capture=None)

        await _fresh(driver)
        capture = PromptCapture(
            tmp_path / "on" / "prompts.jsonl",
            session_id="d25",
            session_seed=42,
            ticks=TICKS,
            agents=AGENTS,
        )
        try:
            on = await _run(driver, tmp_path / "on", capture=capture)
        finally:
            capture.close()
    finally:
        await driver.close()

    assert [report.tick_id for report in on] == [report.tick_id for report in off]
    assert [report.deterministic_digest() for report in on] == [
        report.deterministic_digest() for report in off
    ]
    # The capture really happened: one record per System 1 call, with the tick attributed.
    records = [
        json.loads(line)
        for line in (tmp_path / "on" / "prompts.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    turns = sum(len(report.agents) for report in on)
    assert len(records) == turns > 0
    assert {record["role"] for record in records} == {"s1"}
    assert all(record["messages"] for record in records)
    ticks_with_turns = {report.tick_id for report in on if report.agents}
    assert ticks_with_turns
    assert {record["tick"] for record in records} == ticks_with_turns
    assert all(record["agent_id"] in AGENTS for record in records)

    # The assembled prompt never reaches the trace: the telemetry file cannot carry it.
    prompt_text = records[0]["messages"][0]["content"]
    assert len(prompt_text) > 100
    trace_text = (tmp_path / "on" / "trace.jsonl").read_text(encoding="utf-8")
    assert prompt_text not in trace_text
    assert prompt_text[:80] not in trace_text
    # And the sidecar records only what a probe needs — no scoring, no summary fields.
    assert set(records[0]) == {
        "session_id",
        "role",
        "call_index",
        "tick",
        "agent_id",
        "seed",
        "max_tokens",
        "temperature",
        "structured_output",
        "messages_sha256",
        "messages",
    }
