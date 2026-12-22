"""D53-T1/T2/T3 integration: API facade parity with `socius run`, tick driving and adapter paths."""

from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from socius_engine.api import run_reference_host_loop
from socius_engine.api.engine import create_engine
from socius_engine.cli.commands.common import load_world_fixture
from socius_engine.cli.main import app
from socius_engine.config import Settings
from socius_engine.graph import MigrationRunner, Neo4jConnection, load_fixture
from socius_engine.graph.maintenance import reset_world
from socius_engine.graph.provisioning import provision_role_users
from socius_engine.simulation import ScriptedAdapter, WorldCommand

RUNNER = CliRunner()
TICKS = 11  # tick 10 carries the first scripted external event, so turns act
SEED = 42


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


def _settings(uri: str) -> Settings:
    return Settings(
        neo4j_uri=uri,
        neo4j_user="neo4j",
        neo4j_password="testpass",
        neo4j_database="neo4j",
        _env_file=None,
    )


def _trace_records(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def test_api_reference_host_loop_matches_socius_run_mock_digest(
    neo4j_container: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import asyncio

    import socius_engine.cli.commands.run as run_mod

    uri = neo4j_container.get_connection_url()
    settings = _settings(uri)
    monkeypatch.setattr(run_mod, "get_settings", lambda: settings)

    try:
        asyncio.run(_reseed(uri))
        cli_out = tmp_path / "cli"
        result = RUNNER.invoke(
            app,
            [
                "run",
                "--scenario",
                "demo",
                "--ticks",
                str(TICKS),
                "--seed",
                str(SEED),
                "--mock",
                "--batch-size",
                "16",
                "--out",
                str(cli_out),
            ],
        )
        assert result.exit_code == 0, result.output
        cli_records = _trace_records(cli_out / f"demo-{SEED}" / "trace.jsonl")
        assert len(cli_records) == TICKS

        asyncio.run(_reseed(uri))
        api_trace = tmp_path / "api" / f"demo-{SEED}" / "trace.jsonl"
        api_reports = asyncio.run(
            run_reference_host_loop(
                ticks=TICKS,
                seed=SEED,
                scenario="demo",
                settings=settings,
                trace_path=api_trace,
                batch_size=16,
            )
        )
        assert [r.deterministic_digest() for r in api_reports] == [
            record["recorded_digest"] for record in cli_records
        ]
        api_records = _trace_records(api_trace)
        assert [record["recorded_digest"] for record in api_records] == [
            record["recorded_digest"] for record in cli_records
        ]
        assert [r.tick_id for r in api_reports] == list(range(TICKS))
    finally:
        asyncio.run(_cleanup(uri))


def test_api_drives_run_tick_and_reads_reports_and_world_commands(
    neo4j_container: Any, tmp_path: Path
) -> None:
    import asyncio

    uri = neo4j_container.get_connection_url()
    settings = _settings(uri)

    async def _run() -> None:
        await _reseed(uri)
        engine = await create_engine(
            settings=settings,
            scenario="demo",
            seed=SEED,
            trace_path=tmp_path / "trace.jsonl",
            mock=True,
        )
        async with engine:
            first = await engine.run_tick()
            assert first.tick_id == 0
            assert engine.next_tick == 1
            while engine.next_tick < TICKS:
                await engine.run_tick()

            assert len(engine.reports) == TICKS
            assert [r.tick_id for r in engine.reports] == list(range(TICKS))
            assert engine.next_tick == TICKS

            expected_commands = tuple(
                command for report in engine.reports for command in report.commands
            )
            assert engine.commands == expected_commands
            assert len(engine.world_commands) == len(engine.commands)
            assert all(isinstance(command, WorldCommand) for command in engine.world_commands)
            for dispatch, world in zip(engine.commands, engine.world_commands, strict=True):
                assert world.tick == dispatch.tick_id
                assert world.agent_id == dispatch.agent_id
                assert world.idempotency_key == dispatch.idempotency_key
            assert engine.world_commands, "the mock run should dispatch at least one command"
            assert engine.reports[-1].status == "COMMIT"
            info = engine.inspect_adapter()
            assert info.name == "scripted"
            assert info.protocol_version == "1.0"

    try:
        asyncio.run(_run())
    finally:
        asyncio.run(_cleanup(uri))


def _write_host_adapter(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> str:
    module_name = f"d53_host_runtime_{abs(hash(str(tmp_path)))}"
    (tmp_path / f"{module_name}.py").write_text(
        "from socius_engine.simulation import ScriptedAdapter\n"
        "\n"
        "class HostAdapter(ScriptedAdapter):\n"
        "    loaded_from_host_module = True\n",
        encoding="utf-8",
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    sys.modules.pop(module_name, None)
    importlib.invalidate_caches()
    return module_name


def test_test_defined_adapter_loads_by_path_and_runs_a_tick(
    neo4j_container: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import asyncio

    import socius_engine.cli.commands.run as run_mod

    uri = neo4j_container.get_connection_url()
    settings = _settings(uri)
    module_name = _write_host_adapter(tmp_path, monkeypatch)
    spec = f"{module_name}:HostAdapter"
    monkeypatch.setattr(run_mod, "get_settings", lambda: settings)

    async def _api_run() -> None:
        await _reseed(uri)
        engine = await create_engine(
            settings=settings,
            adapter=spec,
            scenario="demo",
            seed=SEED,
            trace_path=tmp_path / "api-host-trace.jsonl",
            mock=True,
        )
        async with engine:
            assert isinstance(engine.adapter, ScriptedAdapter)
            assert getattr(engine.adapter, "loaded_from_host_module", False) is True
            report = await engine.run_tick()
            assert report.status == "COMMIT"
            assert engine.reports == (report,)

    try:
        asyncio.run(_api_run())
        asyncio.run(_reseed(uri))
        cli_out = tmp_path / "cli-host"
        result = RUNNER.invoke(
            app,
            [
                "run",
                "--scenario",
                "demo",
                "--ticks",
                "1",
                "--seed",
                str(SEED),
                "--mock",
                "--adapter",
                spec,
                "--out",
                str(cli_out),
            ],
        )
        assert result.exit_code == 0, result.output
        records = _trace_records(cli_out / f"demo-{SEED}" / "trace.jsonl")
        assert len(records) == 1
        assert records[0]["status"] == "COMMIT"
    finally:
        asyncio.run(_cleanup(uri))
