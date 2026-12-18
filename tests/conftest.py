"""Shared test fixtures.

Unit tests need no external services; integration/concurrency tests request the ``seeded``
Neo4j fixture, which lazily imports ``testcontainers`` so a unit-only run never requires Docker.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
import pytest_asyncio
from neo4j import AsyncGraphDatabase

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
for entry in (ROOT, SRC):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from socius_engine.domain import WorldFixture  # noqa: E402
from socius_engine.graph import MigrationRunner, load_fixture  # noqa: E402

WORLD = Path(__file__).resolve().parents[1] / "world" / "demo_v1.json"


@pytest.fixture(scope="session")
def neo4j_container():
    from testcontainers.neo4j import Neo4jContainer  # lazy: unit runs don't need Docker

    with Neo4jContainer("neo4j:5.26-community", password="testpass") as container:
        yield container


@pytest_asyncio.fixture
async def seeded(neo4j_container):
    driver = AsyncGraphDatabase.driver(
        neo4j_container.get_connection_url(), auth=("neo4j", "testpass")
    )
    try:
        await MigrationRunner(driver).apply()
        fixture = WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))
        await load_fixture(driver, fixture)
        yield driver
    finally:
        async with driver.session() as session:
            await session.run("MATCH (n) DETACH DELETE n")
        await driver.close()
