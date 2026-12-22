"""D37-T1: CLI mock runs commit identical traces and graph state serial vs batched."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from socius_engine.cli.commands.common import load_world_fixture
from socius_engine.cli.main import app
from socius_engine.config import Settings
from socius_engine.graph import (
    GraphRepository,
    MigrationRunner,
    Neo4jConnection,
    load_fixture,
)
from socius_engine.graph.maintenance import reset_world
from socius_engine.graph.provisioning import provision_role_users


@pytest.fixture(autouse=True)
def _close_stray_event_loop() -> Any:
    """Prevent ``asyncio.run`` in CLI callbacks from leaking pytest-asyncio's clean loop."""
    policy = asyncio.get_event_loop_policy()
    try:
        loop = policy.get_event_loop()
    except RuntimeError:
        loop = None
    if loop is not None and not loop.is_closed():
        loop.close()
    yield


AGENTS = ("kael", "barris", "marta")
TICKS = 11  # tick 10 carries the first scripted external event, so at least one turn acts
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


async def _final_state(uri: str) -> dict[str, Any]:
    conn = Neo4jConnection(uri, "neo4j", "testpass")
    async with conn:
        repo = GraphRepository(conn.driver)
        state = await repo.world_state()
        agents = {}
        for agent in AGENTS:
            core = await repo.agent_core(agent)
            agent_props = dict(core.get("agent") or {})
            location_props = dict(core.get("location") or {})
            # Seed assigns fresh uuid7 ids on every reseed; they are identity, not behaviour.
            agent_props.pop("id", None)
            location_props.pop("id", None)
            agents[agent] = {"agent": agent_props, "location": location_props}
        return {"world_state": state, "agents": agents}


def _invoke_run(
    monkeypatch: Any,
    tmp_path: Path,
    uri: str,
    *,
    label: str,
    batch_size: int,
) -> list[dict[str, Any]]:
    import socius_engine.cli.commands.run as run_mod

    settings = Settings(
        neo4j_uri=uri,
        neo4j_user="neo4j",
        neo4j_password="testpass",
        neo4j_database="neo4j",
        _env_file=None,
    )
    monkeypatch.setattr(run_mod, "get_settings", lambda: settings)
    out = tmp_path / label
    result = CliRunner().invoke(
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
            "--out",
            str(out),
            "--batch-size",
            str(batch_size),
        ],
    )
    assert result.exit_code == 0, result.output
    trace_path = out / f"demo-{SEED}" / "trace.jsonl"
    records = [
        json.loads(line)
        for line in trace_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(records) == TICKS
    return records


def _decision_rows(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for record in records:
        rows.append(
            {
                "tick_id": record["tick_id"],
                "agents": [
                    {
                        "agent_id": agent["agent_id"],
                        "action_type": agent["action_type"],
                        "decision_id": agent["decision_id"],
                        "degraded": agent["degraded"],
                    }
                    for agent in record["agents"]
                ],
            }
        )
    return rows


def _command_rows(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for record in records:
        for command in record["commands"]:
            rows.append({k: v for k, v in command.items() if k != "issued_at"})
    return rows


def test_cli_serial_and_batched_runs_are_identical(
    neo4j_container: Any, monkeypatch: Any, tmp_path: Path
) -> None:
    uri = neo4j_container.get_connection_url()

    asyncio.run(_reseed(uri))
    serial_records = _invoke_run(monkeypatch, tmp_path, uri, label="serial", batch_size=1)
    serial_state = asyncio.run(_final_state(uri))

    asyncio.run(_reseed(uri))
    batched_records = _invoke_run(monkeypatch, tmp_path, uri, label="batched", batch_size=16)
    batched_state = asyncio.run(_final_state(uri))

    assert _decision_rows(batched_records) == _decision_rows(serial_records)
    assert _command_rows(batched_records) == _command_rows(serial_records)
    assert batched_state == serial_state
    assert serial_state["world_state"]["graph_version"] > 0
    assert sum(len(record["commands"]) for record in serial_records) > 0
    assert any(record["cognitive_active"] > 0 for record in serial_records)

    for records in (serial_records, batched_records):
        for record in records:
            assert record["status"] == "COMMIT"
            assert record["tick_id"] in range(TICKS)
            assert {agent["agent_id"] for agent in record["agents"]} <= set(AGENTS)
        acting = {agent["agent_id"] for record in records for agent in record["agents"]}
        assert acting, "the 11-tick run must exercise at least one ACTIVE turn"
        assert acting <= set(AGENTS)
