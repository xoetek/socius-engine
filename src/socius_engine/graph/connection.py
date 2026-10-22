"""Async Neo4j connection management.

Two users enforce the read/write split at the database layer (INV-07): retrieval uses
``socius_ro``, mutation uses ``socius_rw``. The seed/migrations path uses the admin user.
"""

from __future__ import annotations

from neo4j import AsyncDriver, AsyncGraphDatabase, AsyncSession

__all__ = ["Neo4jConnection"]


class Neo4jConnection:
    def __init__(self, uri: str, user: str, password: str, database: str = "neo4j") -> None:
        self.uri = uri
        self.database = database
        self._driver: AsyncDriver = AsyncGraphDatabase.driver(
            uri, auth=(user, password), notifications_min_severity="OFF"
        )

    @property
    def driver(self) -> AsyncDriver:
        return self._driver

    async def close(self) -> None:
        await self._driver.close()

    def session(self, *, database: str | None = None) -> AsyncSession:
        return self._driver.session(database=database or self.database)

    async def verify_connectivity(self) -> None:
        await self._driver.verify_connectivity()

    async def __aenter__(self) -> Neo4jConnection:
        await self.verify_connectivity()
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.close()
