"""D53-R3 (P6a): provisioned read/write DB users, role wiring and admin maintenance path."""

from __future__ import annotations

import asyncio
from typing import Any

from neo4j.exceptions import Neo4jError

from socius_engine.cli.commands.common import load_world_fixture
from socius_engine.graph import (
    GraphRepository,
    MigrationRunner,
    Neo4jConnection,
    load_fixture,
    open_role_connections,
)
from socius_engine.graph.maintenance import reset_world, run_admin_query
from socius_engine.graph.provisioning import provision_role_users

ROLE_CREDS = {
    "read_user": "socius_ro",
    "read_password": "socius_ro",
    "write_user": "socius_rw",
    "write_password": "socius_rw",
}


def test_ro_user_cannot_write_and_rw_user_can_against_real_neo4j(
    neo4j_container: Any,
) -> None:
    uri = neo4j_container.get_connection_url()

    async def _run() -> None:
        admin = Neo4jConnection(uri, "neo4j", "testpass")
        try:
            await reset_world(admin.driver)
            await MigrationRunner(admin.driver).apply()
            # Provisioning is idempotent: run twice on the same credentials.
            await provision_role_users(admin.driver, **ROLE_CREDS)
            await provision_role_users(admin.driver, **ROLE_CREDS)
            await load_fixture(admin.driver, load_world_fixture("demo"))

            # Admin maintenance path (documented): can run a generic write query.
            await run_admin_query(admin.driver, "MERGE (n:D53AdminProbe {key:'a'})")
            admin_rows = await run_admin_query(
                admin.driver, "MATCH (n:D53AdminProbe {key:'a'}) RETURN count(n) AS c"
            )
            assert admin_rows[0]["c"] == 1
            await run_admin_query(admin.driver, "MATCH (n:D53AdminProbe) DELETE n")

            async with open_role_connections(uri, database="neo4j", **ROLE_CREDS) as roles:
                repo = GraphRepository(roles.reader.driver, database="neo4j")
                state = await repo.world_state()
                assert "graph_version" in state
                assert await repo.agent_core("kael") is not None

                # The reader connection is wired with READ_ACCESS: writes are refused.
                with_as_write_refused = False
                try:
                    async with roles.reader.session() as session:
                        await session.run("CREATE (n:D53Forbidden {key:'ro'})")
                except Neo4jError as exc:
                    with_as_write_refused = True
                    assert exc.code == "Neo.ClientError.Statement.AccessMode"
                assert with_as_write_refused, "the ro connection allowed a write"

                # The GraphRepository session is itself read-only even on a write driver.
                repo_on_writer = GraphRepository(roles.writer.driver, database="neo4j")
                repo_read_only_enforced = False
                try:
                    async with repo_on_writer._session() as session:
                        await session.run("CREATE (n:D53Forbidden {key:'repo'})")
                except Neo4jError as exc:
                    repo_read_only_enforced = True
                    assert exc.code == "Neo.ClientError.Statement.AccessMode"
                assert repo_read_only_enforced

                # The writer connection can write and mutate the graph.
                async with roles.writer.session() as session:
                    await session.run("MERGE (n:D53Probe {key:'rw'})")
                async with roles.writer.session() as session:
                    result = await session.run(
                        "MATCH (n:D53Probe {key:'rw'}) DELETE n RETURN count(n) AS c"
                    )
                    record = await result.single()
                    assert record is not None and record["c"] == 1

                # No forbidden probe node was ever created.
                async with roles.reader.session() as session:
                    result = await session.run("MATCH (n:D53Forbidden) RETURN count(n) AS c")
                    record = await result.single()
                    assert record is not None and record["c"] == 0
        finally:
            await admin.close()

    async def _cleanup() -> None:
        admin = Neo4jConnection(uri, "neo4j", "testpass")
        try:
            await reset_world(admin.driver)
        finally:
            await admin.close()

    try:
        asyncio.run(_run())
    finally:
        asyncio.run(_cleanup())
