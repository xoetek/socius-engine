"""Migrations idempotency + seed + consistency checks (M1 exit criterion)."""

from __future__ import annotations

import pytest

from socius_engine.graph import MigrationRunner
from socius_engine.graph.queries import CHECK_QUERIES
from socius_engine.graph.repository import GraphRepository


async def test_migrations_apply_idempotently(seeded):
    records = await MigrationRunner(seeded).apply()
    assert records == []  # already applied on a second run


async def test_seed_loads_demo_counts(seeded):
    async with seeded.session() as session:
        result = await session.run(
            "MATCH (n) RETURN head(labels(n)) AS label, count(n) AS c ORDER BY label"
        )
        counts = {r["label"]: r["c"] async for r in result}
    assert counts.get("Agent") == 3
    assert counts.get("Location") == 2
    assert counts.get("Fact") == 8
    assert counts.get("Task") == 3
    assert counts.get("Event") == 2
    assert counts.get("Item") == 2


@pytest.mark.parametrize("name", sorted(CHECK_QUERIES))
async def test_consistency_checks_zero_rows(seeded, name):
    rows = await GraphRepository(seeded).run_check(name)
    assert rows == [], f"check {name} returned {rows}"
