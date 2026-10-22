"""M8-T1: the consistency checker passes on a clean graph and names the rule on corruption."""

from __future__ import annotations

import json
from pathlib import Path

from socius_engine.cli.commands.consistency import RULES, run_checks
from socius_engine.domain import WorldFixture
from socius_engine.graph import CHECK_QUERIES, GraphRepository, MigrationRunner, load_fixture

WORLD = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"


async def _seed(driver) -> None:
    await MigrationRunner(driver).apply()
    fixture = WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))
    await load_fixture(driver, fixture)


async def test_clean_graph_has_no_violations(seeded):
    await _seed(seeded)
    repo = GraphRepository(seeded)
    results = await run_checks(repo, list(CHECK_QUERIES))
    assert {rule for rule, rows in results.items() if rows} == set()
    assert len(results) == 14 and set(results) == set(RULES)


async def test_corruption_is_reported_with_rule_id(seeded):
    """Remove the agent's open LOCATED_IN → C05 must fire and name itself."""
    await _seed(seeded)
    async with seeded.session() as session:
        await session.run("MATCH (a:Agent {key:'kael'})-[r:LOCATED_IN]->() DELETE r")
    repo = GraphRepository(seeded)
    results = await run_checks(repo, list(CHECK_QUERIES))
    failing = {rule for rule, rows in results.items() if rows}
    assert "C05" in failing
    assert RULES["C05"].startswith("one open LOCATION")


async def test_visibility_null_is_detected(seeded):
    await _seed(seeded)
    async with seeded.session() as session:
        await session.run("MATCH (f:Fact {key:'f_seed_debt'}) REMOVE f.visibility")
    repo = GraphRepository(seeded)
    results = await run_checks(repo, list(CHECK_QUERIES))
    assert "C12" in {rule for rule, rows in results.items() if rows}
