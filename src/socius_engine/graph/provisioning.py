"""Provision the least-privilege Neo4j role users (``socius_ro`` / ``socius_rw``).

The product wiring opens a read-only connection (``reader`` role) for retrieval and a read/write
connection (``editor`` role) for mutation, while admin credentials (``neo4j_user``) stay reserved
for migrations, seeding, provisioning and ``run_admin_query``. Provisioning is idempotent: the
statements can be re-run against an existing deployment (Neo4j 5.26).

Neo4j 5.26 **Community** has no RBAC: ``GRANT ROLE`` is unsupported and ignored gracefully here,
so on Community the separate credentials plus the reader connection's ``READ_ACCESS`` session
access mode enforce the read-only side. On **Enterprise** the ``reader``/``editor`` role grants
are applied and add database-level authorisation on top.
"""

from __future__ import annotations

import re

from neo4j import AsyncDriver, AsyncSession
from neo4j.exceptions import ClientError

__all__ = ["provision_role_users"]

_USERNAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_SAME_PASSWORD_FRAGMENT = "Old password and new password cannot be the same"
_UNSUPPORTED_ADMIN_COMMAND_CODE = "Neo.ClientError.Statement.UnsupportedAdministrationCommand"


def _quote_identifier(name: str) -> str:
    """Validate and backtick-quote a Neo4j username or role identifier."""
    if not _USERNAME_RE.match(name):
        raise ValueError(f"invalid Neo4j identifier: {name!r}")
    return f"`{name}`"


def _quote_password(password: str) -> str:
    """Render ``password`` as a safely escaped Cypher single-quoted string literal."""
    escaped = (
        password.replace("\\", "\\\\")
        .replace("'", "\\'")
        .replace("\n", "\\n")
        .replace("\r", "\\r")
        .replace("\t", "\\t")
    )
    return f"'{escaped}'"


async def _existing_users(session: AsyncSession) -> set[str]:
    """Return the usernames currently defined in the Neo4j instance."""
    result = await session.run("SHOW USERS YIELD user")
    users: set[str] = set()
    async for record in result:
        users.add(str(record["user"]))
    return users


async def _consume(session: AsyncSession, statement: str) -> None:
    result = await session.run(statement)
    await result.consume()


async def _grant_role(session: AsyncSession, role_ident: str, ident: str) -> None:
    """Grant a built-in role; Neo4j Community lacks RBAC and rejects the command."""
    try:
        await _consume(session, f"GRANT ROLE {role_ident} TO {ident}")
    except ClientError as exc:
        if exc.code != _UNSUPPORTED_ADMIN_COMMAND_CODE:
            raise


async def provision_role_users(
    driver: AsyncDriver,
    *,
    read_user: str,
    read_password: str,
    write_user: str,
    write_password: str,
    database: str = "neo4j",
) -> None:
    """Create/update the reader and writer users and grant their built-in roles.

    Runs on an admin session and is safe to call repeatedly: ``CREATE USER ... IF NOT EXISTS``
    creates the user, ``ALTER USER`` enforces the supplied password for existing users, and
    ``GRANT ROLE`` is idempotent in Neo4j 5. Neo4j rejects an ``ALTER USER`` whose password equals
    the current one ("Old password and new password cannot be the same"), so that specific
    ``ClientError`` is ignored to keep re-provisioning idempotent; any other error propagates.
    Neo4j 5.26 Community has no RBAC: ``GRANT ROLE`` raises
    ``UnsupportedAdministrationCommand`` and is ignored gracefully there, so role grants only take
    effect on Enterprise. On Community the separate credentials plus the reader session's
    ``READ_ACCESS`` access mode enforce the read-only side.
    """
    pairs = (
        (read_user, read_password, "reader"),
        (write_user, write_password, "editor"),
    )

    async with driver.session(database=database) as session:
        existing = await _existing_users(session)
        for username, password, role in pairs:
            ident = _quote_identifier(username)
            literal = _quote_password(password)
            role_ident = _quote_identifier(role)
            await _consume(
                session,
                f"CREATE USER {ident} IF NOT EXISTS SET PASSWORD {literal} CHANGE NOT REQUIRED",
            )
            if username in existing:
                try:
                    await _consume(
                        session,
                        f"ALTER USER {ident} SET PASSWORD {literal} CHANGE NOT REQUIRED",
                    )
                except ClientError as exc:
                    if _SAME_PASSWORD_FRAGMENT not in str(exc):
                        raise
            await _grant_role(session, role_ident, ident)
