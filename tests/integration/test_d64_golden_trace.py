"""D64 golden-trace regression: deterministic demo mock CLI run pinned to a committed fixture.

Serial (batch-size 1) and batched (batch-size 16) mock CLI runs are compared against
``tests/fixtures/d64/golden_trace_demo.json`` (the recorded per-tick digests) and against each
other on decision rows and command rows (extending the D37 parity assertion to the golden run).
The one known serial/batched digest divergence (tick 10, covered ``batch_ids``) is pinned as a
strict xfail (D64-OBS-2). Behaviour-neutral: no src, docs or config changes.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from socius_engine.cli.commands.common import load_world_fixture
from socius_engine.cli.main import app
from socius_engine.config import Settings
from socius_engine.graph import (
    MigrationRunner,
    Neo4jConnection,
    load_fixture,
)
from socius_engine.graph.maintenance import reset_world
from socius_engine.graph.provisioning import provision_role_users

SCENARIO = "demo"
SEED = 42
TICKS = 11  # tick 10 carries the first scripted external event, so at least one turn acts
AGENTS = ("kael", "barris", "marta")
SERIAL_BATCH_SIZE = 1
BATCHED_BATCH_SIZE = 16
GOLDEN_PATH = Path(__file__).resolve().parents[1] / "fixtures" / "d64" / "golden_trace_demo.json"


def _drain_event_loop_policy() -> None:
    """Prevent ``asyncio.run`` in CLI callbacks from leaking pytest-asyncio's clean loop."""
    policy = asyncio.get_event_loop_policy()
    try:
        loop = policy.get_event_loop()
    except RuntimeError:
        loop = None
    if loop is not None and not loop.is_closed():
        loop.close()


@pytest.fixture(autouse=True)
def _close_stray_event_loop() -> Any:
    """Prevent ``asyncio.run`` in CLI callbacks from leaking pytest-asyncio's clean loop."""
    _drain_event_loop_policy()
    yield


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
        await load_fixture(conn.driver, load_world_fixture(SCENARIO))


async def _cleanup(uri: str) -> None:
    conn = Neo4jConnection(uri, "neo4j", "testpass")
    async with conn:
        await reset_world(conn.driver)


def _invoke_run(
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
    out = tmp_path / label
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setattr(run_mod, "get_settings", lambda: settings)
        result = CliRunner().invoke(
            app,
            [
                "run",
                "--scenario",
                SCENARIO,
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
    trace_path = out / f"{SCENARIO}-{SEED}" / "trace.jsonl"
    records = [
        json.loads(line)
        for line in trace_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(records) == TICKS
    return records


@pytest.fixture(scope="module")
def golden_runs(
    neo4j_container: Any, tmp_path_factory: pytest.TempPathFactory
) -> Iterator[dict[str, list[dict[str, Any]]]]:
    """Run the serial and batched mock CLI traces once for every test in this module.

    Always resets the world on teardown so later tests in a shared Neo4j see a clean database,
    even when a test fails.
    """
    uri = neo4j_container.get_connection_url()
    tmp_path = tmp_path_factory.mktemp("d64-golden")

    _drain_event_loop_policy()
    asyncio.run(_reseed(uri))
    serial = _invoke_run(tmp_path, uri, label="serial", batch_size=SERIAL_BATCH_SIZE)

    _drain_event_loop_policy()
    asyncio.run(_reseed(uri))
    batched = _invoke_run(tmp_path, uri, label="batched", batch_size=BATCHED_BATCH_SIZE)
    try:
        yield {"serial": serial, "batched": batched}
    finally:
        _drain_event_loop_policy()
        asyncio.run(_cleanup(uri))


def _load_golden() -> dict[str, Any]:
    return dict(json.loads(GOLDEN_PATH.read_text(encoding="utf-8")))


def _recorded_digests(records: list[dict[str, Any]]) -> list[str]:
    return [record["recorded_digest"] for record in records]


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


def test_golden_trace_matches_committed_digests_and_serial_batched_parity(
    golden_runs: dict[str, list[dict[str, Any]]],
) -> None:
    """INV-GOLDEN-1: the demo mock run (seed 42, 11 ticks, kael/barris/marta) reproduces the
    committed golden digests for both the serial (batch-size 1) and batched (batch-size 16)
    paths — only tick 10 differs, by the pinned D64-OBS-2 finding — and the two paths commit
    identical decision rows and identical command rows (excluding ``issued_at``), with every
    tick a COMMIT."""
    golden = _load_golden()
    serial = golden_runs["serial"]
    batched = golden_runs["batched"]

    assert golden["scenario"] == SCENARIO
    assert golden["seed"] == SEED
    assert golden["ticks"] == TICKS
    assert golden["agents"] == list(AGENTS)
    assert golden["serial_batch_size"] == SERIAL_BATCH_SIZE
    assert golden["batched_batch_size"] == BATCHED_BATCH_SIZE

    assert _recorded_digests(serial) == golden["serial_digests"]
    assert _recorded_digests(batched) == golden["batched_digests"]
    assert golden["serial_digests"][:10] == golden["batched_digests"][:10]
    assert golden["serial_digests"][10] != golden["batched_digests"][10]

    # D37 parity assertion extended to the golden run: identical decisions and commands.
    assert _decision_rows(batched) == _decision_rows(serial)
    assert _command_rows(batched) == _command_rows(serial)

    for records in (serial, batched):
        for record in records:
            assert record["status"] == "COMMIT"
            assert record["tick_id"] in range(TICKS)
            assert {agent["agent_id"] for agent in record["agents"]} <= set(AGENTS)
            digest = record["recorded_digest"]
            assert isinstance(digest, str) and len(digest) == 64
        acting = {agent["agent_id"] for record in records for agent in record["agents"]}
        assert acting, "the 11-tick run must exercise at least one ACTIVE turn"
        assert acting <= set(AGENTS)
        assert sum(len(record["commands"]) for record in records) > 0
        assert any(record["cognitive_active"] > 0 for record in records)


@pytest.mark.xfail(
    strict=True,
    reason=(
        "D64-OBS-2: TickReport.batch_ids is digest-covered and empty on the serial path but "
        "['b10-1'] on the batched path; recorded in AUDIT_ANSWERS A9, fixing needs a "
        "digest-contract decision/re-stamp"
    ),
)
def test_golden_trace_serial_and_batched_digests_are_identical(
    golden_runs: dict[str, list[dict[str, Any]]],
) -> None:
    """INV-GOLDEN-2 (D64-OBS-2): every tick's deterministic digest is identical on the serial
    and batched paths, so ``serial_digests == batched_digests``. Known finding D64-OBS-2: tick
    10 differs because ``TickReport.batch_ids`` is digest-covered and empty on the serial path
    but ``('b10-1',)`` on the batched path; fixing it needs a digest-contract decision."""
    serial_digests = _recorded_digests(golden_runs["serial"])
    batched_digests = _recorded_digests(golden_runs["batched"])
    assert serial_digests == batched_digests
