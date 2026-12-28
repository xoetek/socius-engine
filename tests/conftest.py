"""Shared test fixtures.

Unit tests need no external services; integration/concurrency tests request the ``seeded``
Neo4j fixture, which lazily imports ``testcontainers`` so a unit-only run never requires Docker.
"""

from __future__ import annotations

import json
import os
import sys
from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from typing import Any

import pytest
import pytest_asyncio

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
for entry in (ROOT, SRC):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from socius_engine.domain import WorldFixture  # noqa: E402
from socius_engine.graph import (  # noqa: E402
    MigrationRunner,
    create_async_driver,
    load_fixture,
)

WORLD = Path(__file__).resolve().parents[1] / "world" / "demo_v1.json"


@pytest.fixture(scope="session")
def neo4j_container() -> Iterator[Any]:
    # Sandboxed role runs allow loopback only on 7474/7687/7688, so testcontainers' random
    # mapped port is unreachable; an explicit external test Neo4j (same auth, database neo4j)
    # lets the integration suite run there without changing any test semantics.
    external = os.environ.get("SOCIUS_TEST_NEO4J_URI")
    if external:
        url = str(external)

        class _ExternalNeo4j:
            def get_connection_url(self) -> str:
                return url

        yield _ExternalNeo4j()
        return

    from testcontainers.neo4j import Neo4jContainer  # type: ignore[import-untyped]  # lazy: unit runs don't need Docker

    with Neo4jContainer("neo4j:5.26-community", password="testpass") as container:
        yield container


@pytest_asyncio.fixture
async def seeded(neo4j_container: Any) -> AsyncIterator[Any]:
    driver = create_async_driver(neo4j_container.get_connection_url(), auth=("neo4j", "testpass"))
    try:
        await MigrationRunner(driver).apply()
        fixture = WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))
        await load_fixture(driver, fixture)
        yield driver
    finally:
        async with driver.session() as session:
            await session.run("MATCH (n) DETACH DELETE n")
        await driver.close()
