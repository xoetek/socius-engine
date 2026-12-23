"""D57 integration: non-default day clock drives the real day-boundary planner on Neo4j."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from socius_engine.domain import WorldFixture
from socius_engine.domain.day_clock import day_end_tick, plan_daily_task
from socius_engine.graph import GraphRepository, load_fixture
from socius_engine.graph.maintenance import reset_world
from socius_engine.graph.writer import Writer
from socius_engine.orchestrator import EventQueue, TickEngine
from socius_engine.simulation import ScriptedAdapter
from socius_engine.telemetry import TraceWriter

WORLD = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"
AGENTS = ["kael", "barris", "marta"]
DISPLAY_NAMES = {
    "kael": "Kael",
    "barris": "Barris",
    "marta": "Marta",
    "karczma": "Karczma",
    "rynek": "Rynek",
}
# D80: the demo fixture snapshot carries display names, so planner titles speak names while
# plan.target stays the raw key.
REFS = {
    "agents": [{"key": key, "name": DISPLAY_NAMES[key]} for key in AGENTS],
    "locations": [{"key": key, "name": DISPLAY_NAMES[key]} for key in ("karczma", "rynek")],
}
SESSION = "d57:integration"


def _fixture() -> WorldFixture:
    return WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))


async def _reseed(driver: Any) -> None:
    await reset_world(driver)
    await load_fixture(driver, _fixture())


async def _rows(driver: Any, query: str, **params: Any) -> list[dict[str, Any]]:
    async with driver.session() as session:
        result = await session.run(query, **params)
        return [dict(record) async for record in result]


async def _planner_tasks(driver: Any) -> list[dict[str, Any]]:
    return await _rows(
        driver,
        "MATCH (t:Entity:Task) WHERE t.created_by = 'planner' "
        "RETURN t.key AS key, properties(t) AS props ORDER BY t.key",
    )


async def _planner_audits(driver: Any, tick: int) -> list[dict[str, Any]]:
    return await _rows(
        driver,
        "MATCH (t:_TurnAudit) WHERE t.turn_key = $turn RETURN t.turn_key AS key",
        turn=f"{SESSION}:planner:{tick}:planner",
    )


def _engine(
    driver: Any,
    tmp_path: Path,
    *,
    adapter: ScriptedAdapter,
    ticks_per_day: int,
    tick: int,
) -> tuple[TickEngine, Any]:
    trace = TraceWriter(tmp_path / f"trace-{ticks_per_day}-{tick}.jsonl")
    engine = TickEngine(
        adapter=adapter,
        event_queue=EventQueue(),
        trace=trace,
        session_seed=42,
        agents=list(AGENTS),
        session_id=SESSION,
        repository=GraphRepository(driver),
        writer=Writer(driver),
        enable_planner=True,
        ticks_per_day=ticks_per_day,
    )
    return engine, trace


@pytest.mark.parametrize("ticks_per_day", [8, 40])
async def test_non_boundary_ticks_do_not_plan_under_non_default_clock(
    seeded: Any, tmp_path: Path, ticks_per_day: int
) -> None:
    fixture = _fixture()
    for tick in (1, ticks_per_day - 1, ticks_per_day + 1):
        await _reseed(seeded)
        adapter = ScriptedAdapter()
        await adapter.initialize_world(fixture.model_dump(mode="json", by_alias=True), seed=42)
        engine, trace = _engine(
            seeded, tmp_path, adapter=adapter, ticks_per_day=ticks_per_day, tick=tick
        )
        try:
            report = await engine.run_tick(tick)
        finally:
            trace.close()
        assert report.status == "COMMIT"
        assert report.ticks_per_day == ticks_per_day
        assert engine.planner_errors == []
        assert await _planner_tasks(seeded) == []
        assert await _planner_audits(seeded, tick) == []


@pytest.mark.parametrize("ticks_per_day", [8, 40])
async def test_boundary_tick_plans_day_two_keys_and_configured_due_tick(
    seeded: Any, tmp_path: Path, ticks_per_day: int
) -> None:
    await _reseed(seeded)
    fixture = _fixture()
    adapter = ScriptedAdapter()
    await adapter.initialize_world(fixture.model_dump(mode="json", by_alias=True), seed=42)
    tick = ticks_per_day  # day 2 boundary under the configured clock
    engine, trace = _engine(
        seeded, tmp_path, adapter=adapter, ticks_per_day=ticks_per_day, tick=tick
    )
    try:
        report = await engine.run_tick(tick)
    finally:
        trace.close()

    assert report.status == "COMMIT"
    assert report.ticks_per_day == ticks_per_day
    assert engine.planner_errors == []
    assert len(await _planner_audits(seeded, tick)) == 1

    expected = [
        plan
        for agent in sorted(AGENTS)
        if (plan := plan_daily_task(42, 2, agent, REFS, ticks_per_day=ticks_per_day)) is not None
    ]
    assert expected
    rows = await _planner_tasks(seeded)
    assert [row["key"] for row in rows] == [plan.task_key for plan in expected]
    for row, plan in zip(rows, expected, strict=True):
        props = row["props"]
        assert row["key"] == f"daily:2:{plan.assignee}:0"
        assert props["due_tick"] == day_end_tick(2, ticks_per_day=ticks_per_day)
        assert props["due_tick"] == 2 * ticks_per_day - 1
        assert props["created_tick"] == tick
        assert props["assignee_key"] == plan.assignee
        assert props["title"] == plan.title
