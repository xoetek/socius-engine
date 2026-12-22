"""Async Neo4j connection management.

``Neo4jConnection`` itself is role-neutral; its session access mode is chosen per connection.
The read/write split (INV-07) is enforced by the product wiring: :func:`open_role_connections`
opens a reader connection (``socius_ro``, ``READ_ACCESS`` session mode) for ``GraphRepository``
and an editor connection (``socius_rw``, ``WRITE_ACCESS``) for ``Writer``. Admin credentials
(``neo4j_user``) are reserved for migrations, seeding, provisioning and ``run_admin_query``.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from neo4j import READ_ACCESS, WRITE_ACCESS, AsyncDriver, AsyncGraphDatabase, AsyncSession, Auth

__all__ = [
    "Neo4jConnection",
    "RoleConnections",
    "create_async_driver",
    "open_role_connections",
]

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
    def __init__(
        self,
        uri: str,
        user: str,
        password: str,
        database: str = "neo4j",
        *,
        access_mode: str = WRITE_ACCESS,
    ) -> None:
        self.uri = uri
        self.database = database
        self._access_mode = access_mode
        self._driver: AsyncDriver = create_async_driver(uri, auth=(user, password))

    @property
    def driver(self) -> AsyncDriver:
        return self._driver

    async def close(self) -> None:
        await self._driver.close()

    def session(self, *, database: str | None = None) -> AsyncSession:
        return self._driver.session(
            database=database or self.database,
            default_access_mode=self._access_mode,
        )

    async def verify_connectivity(self) -> None:
        await self._driver.verify_connectivity()

    async def __aenter__(self) -> Neo4jConnection:
        await self.verify_connectivity()
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.close()


@dataclass
class RoleConnections:
    """Paired reader/writer connections for the product turn path."""

    reader: Neo4jConnection
    writer: Neo4jConnection

    async def __aenter__(self) -> RoleConnections:
        try:
            await self.reader.verify_connectivity()
            await self.writer.verify_connectivity()
        except BaseException:
            await self.close()
            raise
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.close()

    async def close(self) -> None:
        try:
            await self.reader.close()
        finally:
            await self.writer.close()


def open_role_connections(
    uri: str,
    *,
    database: str = "neo4j",
    read_user: str,
    read_password: str,
    write_user: str,
    write_password: str,
) -> RoleConnections:
    """Build the paired reader (``socius_ro``) and writer (``socius_rw``) connections.

    Least-privilege split: the two roles use separate credentials *and* the driver enforces a
    read-only session (``READ_ACCESS``) on the reader, so a write issued through it fails with
    ``Neo.ClientError.Statement.AccessMode`` even if the credentials were over-privileged. On
    Neo4j Enterprise, :func:`socius_engine.graph.provisioning.provision_role_users` additionally
    grants the ``reader``/``editor`` roles to those users. Neo4j 5.26 Community has no RBAC
    (``GRANT ROLE`` is unsupported), so there the credentials plus the ``READ_ACCESS`` session
    access mode are the enforcement layer for the read-only side.
    """
    return RoleConnections(
        reader=Neo4jConnection(
            uri, read_user, read_password, database=database, access_mode=READ_ACCESS
        ),
        writer=Neo4jConnection(
            uri, write_user, write_password, database=database, access_mode=WRITE_ACCESS
        ),
    )
