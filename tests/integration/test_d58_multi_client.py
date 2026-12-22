"""D58 integration: INV-04 tick-cursor guard, session paths/driver lock, rewind bindings/idempotency."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from socius_engine.api import (
    DriverLockError,
    TraceCursor,
    TraceView,
    create_engine,
    driver_lock_path,
    session_trace_path,
)
from socius_engine.cli.commands.common import load_world_fixture
from socius_engine.cli.main import app
from socius_engine.config import Settings
from socius_engine.graph import (
    GraphRepository,
    MigrationRunner,
    Neo4jConnection,
    Writer,
    load_fixture,
)
from socius_engine.graph.maintenance import reset_world
from socius_engine.graph.provisioning import provision_role_users

WORLD = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"


@pytest.fixture(autouse=True)
def _close_stray_event_loop() -> Any:
    """Prevent ``asyncio.run`` after a pytest-asyncio test from leaking its clean loop."""
    policy = asyncio.get_event_loop_policy()
    try:
        loop = policy.get_event_loop()
    except RuntimeError:
        loop = None
    if loop is not None and not loop.is_closed():
        loop.close()
    yield


def _settings(uri: str, tmp_path: Path | None = None) -> Settings:
    return Settings(
        neo4j_uri=uri,
        neo4j_user="neo4j",
        neo4j_password="testpass",
        neo4j_database="neo4j",
        trace_dir=str(tmp_path) if tmp_path is not None else "traces/",
        _env_file=None,
    )


async def _reseed(uri: str) -> None:
    conn = Neo4jConnection(uri, "neo4j", "testpass")
    async with conn:
        await reset_world(conn.driver)
        await MigrationRunner(conn.driver).apply()
        await provision_role_users(
            conn.driver,
            read_user="socius_ro",
            read_password="socius_ro",
            write_user="socius_rw",
            write_password="socius_rw",
        )
        await load_fixture(conn.driver, load_world_fixture("demo"))


async def _cleanup(uri: str) -> None:
    conn = Neo4jConnection(uri, "neo4j", "testpass")
    async with conn:
        await reset_world(conn.driver)


async def _world_tick(uri: str) -> int:
    conn = Neo4jConnection(uri, "neo4j", "testpass")
    async with conn:
        repo = GraphRepository(conn.driver)
        state = await repo.world_state()
        return int(state["tick"])


async def _agent_keys(uri: str) -> set[str]:
    conn = Neo4jConnection(uri, "neo4j", "testpass")
    async with conn, conn.driver.session() as session:
        result = await session.run("MATCH (a:Agent) RETURN a.key AS key")
        return {str(record["key"]) async for record in result}


def test_inv04_seal_tick_guard_prevents_a_lagging_writer_moving_backwards(
    neo4j_container: Any,
) -> None:
    uri = neo4j_container.get_connection_url()

    async def _run() -> None:
        await _reseed(uri)
        try:
            conn = Neo4jConnection(uri, "neo4j", "testpass")
            async with conn:
                repo = GraphRepository(conn.driver)
                writer = Writer(conn.driver)
                assert (await repo.world_state())["tick"] == 0

                await writer.seal_tick(5)
                assert (await repo.world_state())["tick"] == 5

                # A lagging writer (a replayed/old tick) cannot move the cursor backwards: the
                # guarded L5 match is empty, so the world tick stays at 5.
                await writer.seal_tick(3)
                assert (await repo.world_state())["tick"] == 5
                await writer.seal_tick(2)
                assert (await repo.world_state())["tick"] == 5

                await writer.seal_tick(6)
                assert (await repo.world_state())["tick"] == 6
                await writer.seal_tick(6)
                assert (await repo.world_state())["tick"] == 6
        finally:
            await _cleanup(uri)

    asyncio.run(_run())


def test_create_engine_session_trace_paths_do_not_collide_and_lock_refuses_second_driver(
    neo4j_container: Any, tmp_path: Path
) -> None:
    uri = neo4j_container.get_connection_url()
    settings = _settings(uri, tmp_path)

    async def _run() -> None:
        await _reseed(uri)
        try:
            engine_a = await create_engine(
                settings=settings,
                adapter="null",
                scenario="demo",
                seed=42,
                session_id="session-a",
                mock=True,
            )
            try:
                assert engine_a.trace_path == session_trace_path(
                    tmp_path, scenario="demo", seed=42, session_id="session-a"
                )
                assert "sessions" in engine_a.trace_path.parts
                assert driver_lock_path(engine_a.trace_path).is_file()
                with pytest.raises(DriverLockError, match="already driven"):
                    await create_engine(
                        settings=settings,
                        adapter="null",
                        scenario="demo",
                        seed=42,
                        session_id="session-a",
                        mock=True,
                    )
                engine_b = await create_engine(
                    settings=settings,
                    adapter="null",
                    scenario="demo",
                    seed=42,
                    session_id="session-b",
                    mock=True,
                )
                try:
                    assert engine_a.trace_path != engine_b.trace_path
                    assert engine_a.trace_path.name == "trace.jsonl"
                    assert engine_b.trace_path.name == "trace.jsonl"
                    assert driver_lock_path(engine_b.trace_path).is_file()
                finally:
                    await engine_b.close()
                assert not driver_lock_path(engine_b.trace_path).exists()
            finally:
                await engine_a.close()
            assert not driver_lock_path(engine_a.trace_path).exists()
        finally:
            await _cleanup(uri)

    asyncio.run(_run())


def test_rewind_restores_bindings_and_duplicate_key_survives_rewind(
    neo4j_container: Any, tmp_path: Path
) -> None:
    uri = neo4j_container.get_connection_url()
    settings = _settings(uri)

    async def _run() -> None:
        await _reseed(uri)
        try:
            trace_path = tmp_path / "live.jsonl"
            engine = await create_engine(
                settings=settings,
                adapter="scripted",
                scenario="demo",
                seed=42,
                trace_path=trace_path,
                mock=True,
                batch_size=1,
                interactive=True,
            )
            view = TraceView(trace_path, session_id=engine.session_id)
            try:
                binding = engine.bind_client("alice", "kael")
                assert binding.agent_id == "kael"
                first_receipt = engine.submit_external_event(
                    summary="host signal",
                    actor_id="kael",
                    target_ids=("marta",),
                    client_id="alice",
                    idempotency_key="k1",
                )
                assert first_receipt.status == "accepted"
                first = await engine.step()
                assert first.tick_id == 0
                original_event = first.external_events[0]
                assert original_event.client_id == "alice"
                assert original_event.idempotency_key == "k1"
                second = await engine.step()
                assert second.tick_id == 1

                page = view.read_after(TraceCursor(engine.session_id, -1), limit=1)
                assert [row.tick_id for row in page.rows] == [0]
                assert page.row_keys == (f"{engine.session_id}:tick:0",)
                assert view.world_state().tick == 1

                bundle = tmp_path / "bundle"
                await engine.save_session(bundle)
                manifest = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))
                assert manifest["client_bindings"] == [{"client_id": "alice", "agent_id": "kael"}]

                # A pending (not yet ticked) accepted key also stays a duplicate after rewind.
                pending_later = engine.submit_external_event(
                    summary="pending after save",
                    actor_id="kael",
                    client_id="alice",
                    idempotency_key="k2",
                )
                assert pending_later.status == "accepted"

                # Unbind after saving; rewind restores the saved binding registry.
                assert engine.unbind("alice") is not None
                assert engine.binding_for_client("alice") is None
                replayed = await engine.rewind(0)
                assert replayed.tick_id == 0
                assert replayed.deterministic_digest() == first.deterministic_digest()
                assert engine.binding_for_client("alice") == "kael"
                assert engine.bindings == (binding,)

                # The reader over the rewritten trace reopens the stream on the inode change.
                rewritten = view.read_after(TraceCursor(engine.session_id, -1), limit=2)
                assert [row.tick_id for row in rewritten.rows] == [0]
                assert rewritten.reopened is True
                assert view.world_state().tick == 0

                # An idempotency key accepted before the rewind stays a duplicate afterwards.
                duplicate = engine.submit_external_event(
                    summary="host signal",
                    actor_id="kael",
                    client_id="alice",
                    idempotency_key="k1",
                )
                assert duplicate.status == "duplicate"
                assert duplicate.event_id == original_event.event_id
                assert duplicate.tick_id == 0
                duplicate_pending = engine.submit_external_event(
                    summary="pending after save",
                    actor_id="kael",
                    client_id="alice",
                    idempotency_key="k2",
                )
                assert duplicate_pending.status == "duplicate"
                resumed = await engine.step()
                assert resumed.tick_id == 1
                assert resumed.external_events == ()
                assert [receipt.status for receipt in resumed.ingress_outcomes] == [
                    "duplicate",
                    "duplicate",
                ]
            finally:
                view.close()
                await engine.close()

            # Client identity never becomes an Agent node (client_id is a submission attribute).
            assert await _agent_keys(uri) == {"kael", "barris", "marta"}
        finally:
            await _cleanup(uri)

    asyncio.run(_run())


def test_real_engine_view_reads_rows_tick_by_tick_and_snapshot(
    neo4j_container: Any, tmp_path: Path
) -> None:
    uri = neo4j_container.get_connection_url()
    settings = _settings(uri)

    async def _run() -> None:
        await _reseed(uri)
        try:
            trace_path = tmp_path / "view-trace.jsonl"
            engine = await create_engine(
                settings=settings,
                adapter="null",
                scenario="demo",
                seed=42,
                trace_path=trace_path,
                mock=True,
                batch_size=1,
            )
            view = TraceView(trace_path)
            try:
                cursor = TraceCursor(engine.session_id, -1)
                await engine.step()
                page = view.read_after(cursor, limit=1)
                assert [row.tick_id for row in page.rows] == [0]
                assert page.reopened is False
                # The reader does not need to keep up: a second tick commits while it is idle.
                await engine.step()
                page = view.read_after(page.cursor, limit=1)
                assert [row.tick_id for row in page.rows] == [1]
                assert page.reopened is False
                snapshot = view.world_state()
                assert snapshot.tick == 1
                assert snapshot.session_id == engine.session_id
                assert snapshot.trace_id == f"{engine.session_id}:tick:1"
                assert snapshot.graph_version is not None
            finally:
                view.close()
                await engine.close()
        finally:
            await _cleanup(uri)

    asyncio.run(_run())


def test_cli_run_takes_and_releases_the_session_driver_lock(
    neo4j_container: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import socius_engine.cli.commands.run as run_mod

    uri = neo4j_container.get_connection_url()
    settings = _settings(uri, tmp_path)
    asyncio.run(_reseed(uri))
    try:
        monkeypatch.setattr(run_mod, "get_settings", lambda: settings)
        out = tmp_path / "cli"
        trace_path = session_trace_path(
            out, scenario="demo", seed=42, session_id="run:42", legacy_default=True
        )
        lock_path = driver_lock_path(trace_path)
        args = ["run", "--scenario", "demo", "--ticks", "0", "--seed", "42", "--mock"]
        args += ["--out", str(out)]
        first = CliRunner().invoke(app, args)
        assert first.exit_code == 0, first.output
        assert trace_path.is_file()
        assert not lock_path.exists()
        # A second run on the same session succeeds because the first released the lock.
        second = CliRunner().invoke(app, args)
        assert second.exit_code == 0, second.output
        assert not lock_path.exists()
    finally:
        asyncio.run(_cleanup(uri))
