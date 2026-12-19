"""Async Neo4j connection management.

Two users enforce the read/write split at the database layer (INV-07): retrieval uses
``socius_ro``, mutation uses ``socius_rw``. The seed/migrations path uses the admin user.
"""

from __future__ import annotations

import logging
from typing import Any

from neo4j import AsyncDriver, AsyncGraphDatabase, AsyncSession, Auth

__all__ = ["Neo4jConnection", "create_async_driver"]

_NOTIFICATION_LOGGER = "neo4j.notifications"


def _silence_notification_logger() -> None:
    """Keep the Neo4j server-notification logger quiet without touching other loggers."""
    logging.getLogger(_NOTIFICATION_LOGGER).setLevel(logging.ERROR)


_silence_notification_logger()


def create_async_driver(
    uri: str,
    *,
    auth: tuple[str, str] | Auth | None = None,
    **config: Any,
) -> AsyncDriver:
    """Open an async Neo4j driver with server notifications disabled."""
    _silence_notification_logger()
    config.pop("notifications_min_severity", None)
    return AsyncGraphDatabase.driver(uri, auth=auth, notifications_min_severity="OFF", **config)


class Neo4jConnection:
    def __init__(self, uri: str, user: str, password: str, database: str = "neo4j") -> None:
        self.uri = uri
        self.database = database
        self._driver: AsyncDriver = create_async_driver(uri, auth=(user, password))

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
