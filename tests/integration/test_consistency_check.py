"""M8-T1: the consistency checker passes on a clean graph and names the rule on corruption."""

from __future__ import annotations

import json
from pathlib import Path

from socius_engine.domain import WorldFixture
from socius_engine.graph import CHECK_QUERIES, GraphRepository, MigrationRunner, load_fixture
from socius_engine.orchestrator import ConsistencyChecker
from socius_engine.orchestrator.consistency import RULES

WORLD = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"


async def _seed(driver) -> None:
    await MigrationRunner(driver).apply()
    fixture = WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))
    await load_fixture(driver, fixture)


async def test_clean_graph_has_no_violations(seeded):
    await _seed(seeded)
    repo = GraphRepository(seeded)
    report = await ConsistencyChecker(repo).run(list(CHECK_QUERIES))
    assert report.ok
    assert len(report.violations) == 14 and set(report.violations) == set(RULES)


async def test_corruption_is_reported_with_rule_id(seeded):
    """Remove the agent's open LOCATED_IN → C05 must fire and name itself."""
    await _seed(seeded)
    async with seeded.session() as session:
        await session.run("MATCH (a:Agent {key:'kael'})-[r:LOCATED_IN]->() DELETE r")
    repo = GraphRepository(seeded)
    report = await ConsistencyChecker(repo).run(list(CHECK_QUERIES))
    assert "C05" in report.failing_rules and not report.ok
    assert RULES["C05"].startswith("one open LOCATION")


async def test_visibility_null_is_detected(seeded):
    await _seed(seeded)
    async with seeded.session() as session:
        await session.run("MATCH (f:Fact {key:'f_seed_debt'}) REMOVE f.visibility")
    repo = GraphRepository(seeded)
    report = await ConsistencyChecker(repo).run(list(CHECK_QUERIES))
    assert "C12" in report.failing_rules


async def test_trace_findings_flag_degraded_ticks(seeded, tmp_path):
    """A trace with a degraded tick is reported even when the graph is clean."""
    await _seed(seeded)
    trace = tmp_path / "trace.jsonl"
    trace.write_text(
        json.dumps({"tick_id": 0, "degraded": True, "recorded_digest": "x"})
        + "\n"
        + json.dumps({"tick_id": 1, "degraded": False})
        + "\n",
        encoding="utf-8",
    )
    repo = GraphRepository(seeded)
    report = await ConsistencyChecker(repo).run(["C05_location_cardinality"], trace=trace)
    assert report.ok is False
    assert any("degraded" in f for f in report.trace_findings)
    assert any("no digest" in f for f in report.trace_findings)
