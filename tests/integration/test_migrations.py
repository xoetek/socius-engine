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
    expected = {"Agent": 3, "Location": 2, "Fact": 8, "Task": 3, "Event": 2, "Item": 3}
    counts: dict[str, int] = {}
    async with seeded.session() as session:
        for label in expected:
            result = await session.run(f"MATCH (n:{label}) RETURN count(n) AS c")
            record = await result.single()
            counts[label] = int(record["c"]) if record else 0
    assert counts == expected


@pytest.mark.parametrize("name", sorted(CHECK_QUERIES))
async def test_consistency_checks_zero_rows(seeded, name):
    rows = await GraphRepository(seeded).run_check(name)
    assert rows == [], f"check {name} returned {rows}"
