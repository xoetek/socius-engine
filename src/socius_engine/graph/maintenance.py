"""Maintenance operations on the SSoT (reset, counts).

These live in ``graph/`` so that "only ``graph/`` speaks Cypher" stays literally true (thesis 4.2,
INV-07): the CLI, the benchmark harness and the concurrency suite call functions here instead of
opening ad-hoc sessions.
"""

from __future__ import annotations

from typing import Any

from neo4j import AsyncDriver, AsyncSession

__all__ = ["reset_world", "count_entities", "world_is_empty", "run_admin_query"]


async def reset_world(driver: AsyncDriver, *, database: str = "neo4j") -> None:
    """Delete every node (data only); schema DDL stays and remains idempotent."""
    async with driver.session(database=database) as session:
        await session.run("MATCH (n) CALL { WITH n DETACH DELETE n } IN TRANSACTIONS OF 10000 ROWS")


async def count_entities(driver: AsyncDriver, *, database: str = "neo4j") -> dict[str, int]:
    """Count the entity nodes by label, in one deterministic query."""
    async with driver.session(database=database) as session:
        result = await session.run(
            "MATCH (n:Entity) UNWIND labels(n) AS label WITH label, count(*) AS c "
            "WHERE label <> 'Entity' RETURN label, c ORDER BY label"
        )
        return {record["label"]: int(record["c"]) async for record in result}


async def world_is_empty(driver: AsyncDriver, *, database: str = "neo4j") -> bool:
    counts = await count_entities(driver, database=database)
    return not any(counts.values())


async def run_admin_query(
    driver: AsyncDriver,
    query: str,
    params: dict[str, Any] | None = None,
    *,
    database: str = "neo4j",
) -> list[dict[str, Any]]:
    """The one documented admin/rw generic-Cypher path (maintenance/tests/migrations).

    Never used on the product turn path: retrieval goes through ``GraphRepository`` typed readers
    (``socius_ro``) and mutation through ``Writer`` (``socius_rw``). This helper exists so test
    harnesses, maintenance and migrations do not have to open raw sessions, and it is the single
    documented exception (thesis 4.2). Admin credentials (``neo4j_user``) are also used for
    migrations, seeding and provisioning.
    """

    async def _run(session: AsyncSession) -> list[dict[str, Any]]:
        result = await session.run(query, **(params or {}))
        return [dict(record) async for record in result]

    async with driver.session(database=database) as session:
        return await _run(session)
