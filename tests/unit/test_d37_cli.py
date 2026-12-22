"""D37-T5: CLI smoke/argument tests plus the T1 scenario/batch-size contract."""

from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from socius_engine.cli.commands.common import (
    REPO_ROOT,
    load_world_fixture,
    scenario_path,
)
from socius_engine.cli.main import app
from socius_engine.config import Settings
from socius_engine.domain import AgentTurnReport, TickReport, WorldFixture

RUNNER = CliRunner()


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


class _FakeConnection:
    def __init__(self) -> None:
        self.driver = object()
        self.database = "neo4j"


class _FakeRoleConnections:
    """Async context manager with just the attributes ``run.py`` reads for a 0-tick run."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        del args, kwargs
        self.reader = _FakeConnection()
        self.writer = _FakeConnection()

    async def __aenter__(self) -> _FakeRoleConnections:
        return self

    async def __aexit__(self, *exc: object) -> bool:
        return False


def _report(tick: int, *, degraded: bool = False) -> TickReport:
    report = TickReport(
        session_id="s",
        tick_id=tick,
        status="COMMIT",
        degraded=degraded,
        rng_seed=42,
        graph_version_before=tick,
        graph_version_after=tick + 1,
        agents=(
            AgentTurnReport(agent_id="kael", action_type="WAIT", attempts=1, context_tokens=400),
        ),
        trace_id=f"s:{tick}",
        started_at=datetime.now(UTC),
        finished_at=datetime.now(UTC),
    )
    return report.model_copy(update={"recorded_digest": report.deterministic_digest()})


def _write_trace(tmp_path: Path, reports: list[TickReport]) -> Path:
    path = tmp_path / "trace.jsonl"
    path.write_text(
        "\n".join(json.dumps(r.model_dump(mode="json"), ensure_ascii=False) for r in reports)
        + "\n",
        encoding="utf-8",
    )
    return path


def test_main_help_lists_all_commands() -> None:
    result = RUNNER.invoke(app, ["--help"])
    assert result.exit_code == 0, result.output
    for command in (
        "run",
        "db",
        "init-world",
        "gen-world",
        "replay",
        "view",
        "conflict-test",
        "consistency-check",
        "bench",
    ):
        assert command in result.output


@pytest.mark.parametrize(
    "argv",
    [
        ["run", "--help"],
        ["db", "--help"],
        ["db", "init", "--help"],
        ["db", "reset", "--help"],
        ["init-world", "--help"],
        ["gen-world", "--help"],
        ["replay", "--help"],
        ["view", "--help"],
        ["conflict-test", "--help"],
        ["consistency-check", "--help"],
        ["bench", "--help"],
    ],
)
def test_each_command_help_exits_zero(argv: list[str]) -> None:
    result = RUNNER.invoke(app, argv)
    assert result.exit_code == 0, result.output
    assert "Usage" in result.output or "Options" in result.output


def test_run_help_shows_scenario_and_batch_size() -> None:
    result = RUNNER.invoke(app, ["run", "--help"])
    assert result.exit_code == 0, result.output
    assert "--scenario" in result.output
    assert "--batch-size" in result.output
    assert "settings.batch_size" in result.output


def test_gen_world_to_temp_file_round_trips(tmp_path: Path) -> None:
    out = tmp_path / "village.json"
    result = RUNNER.invoke(
        app,
        [
            "gen-world",
            "--agents",
            "4",
            "--seed",
            "7",
            "--cognitive-ratio",
            "0.5",
            "--out",
            str(out),
        ],
    )
    assert result.exit_code == 0, result.output
    assert out.exists()

    raw = out.read_text(encoding="utf-8")
    assert '"from"' in raw
    assert '"from_key"' not in raw

    fixture = WorldFixture.model_validate_json(raw)
    loaded = load_world_fixture(str(out))
    assert loaded.model_dump(mode="json", by_alias=True) == fixture.model_dump(
        mode="json", by_alias=True
    )
    assert len(fixture.agents) == 4


def test_gen_world_default_output_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    result = RUNNER.invoke(app, ["gen-world", "--agents", "4", "--seed", "42"])
    assert result.exit_code == 0, result.output
    default = tmp_path / "scenarios" / "generated" / "village-42.json"
    assert default.exists()
    fixture = WorldFixture.model_validate_json(default.read_text(encoding="utf-8"))
    assert len(fixture.agents) == 4


def test_replay_cli_argument_handling(tmp_path: Path) -> None:
    trace = _write_trace(tmp_path, [_report(t) for t in range(3)])

    ok = RUNNER.invoke(app, ["replay", str(trace)])
    assert ok.exit_code == 0, ok.output
    assert "replay ok" in ok.output

    ranged = RUNNER.invoke(app, ["replay", "--from-tick", "1", "--to-tick", "2", str(trace)])
    assert ranged.exit_code == 0, ranged.output

    missing = RUNNER.invoke(app, ["replay", str(tmp_path / "missing.jsonl")])
    assert missing.exit_code != 0

    into_session = RUNNER.invoke(app, ["replay", "--into-session", str(trace)])
    assert into_session.exit_code != 0


def test_view_cli_argument_handling(tmp_path: Path) -> None:
    trace = _write_trace(tmp_path, [_report(t) for t in range(3)])

    tick = RUNNER.invoke(app, ["view", str(trace), "--tick", "1"])
    assert tick.exit_code == 0, tick.output
    assert "tick 1" in tick.output

    limit = RUNNER.invoke(app, ["view", str(trace), "--limit", "2"])
    assert limit.exit_code == 0, limit.output

    json_out = RUNNER.invoke(app, ["view", str(trace), "--json"])
    assert json_out.exit_code == 0, json_out.output
    assert "tick_id" in json_out.output

    missing = RUNNER.invoke(app, ["view", str(tmp_path / "missing.jsonl")])
    assert missing.exit_code != 0


def _patch_init_and_seed(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    import socius_engine.cli.commands.db as db_mod
    import socius_engine.cli.commands.init_world as init_mod

    calls: list[dict[str, Any]] = []

    async def recorder(
        settings: Settings, *, scenario: str, seed: int, reset: bool, force: bool
    ) -> None:
        del settings
        calls.append({"scenario": scenario, "seed": seed, "reset": reset, "force": force})

    monkeypatch.setattr(db_mod, "init_and_seed", recorder)
    monkeypatch.setattr(init_mod, "init_and_seed", recorder)
    monkeypatch.setattr(db_mod, "get_settings", lambda: Settings(_env_file=None))
    monkeypatch.setattr(init_mod, "get_settings", lambda: Settings(_env_file=None))
    return calls


def test_db_and_init_world_forward_options(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _patch_init_and_seed(monkeypatch)

    db_init = RUNNER.invoke(
        app, ["db", "init", "--scenario", "demo", "--seed", "7", "--reset", "--force"]
    )
    assert db_init.exit_code == 0, db_init.output
    assert calls[-1] == {"scenario": "demo", "seed": 7, "reset": True, "force": True}

    db_reset = RUNNER.invoke(app, ["db", "reset", "--scenario", "demo", "--seed", "9"])
    assert db_reset.exit_code == 0, db_reset.output
    assert calls[-1] == {"scenario": "demo", "seed": 9, "reset": True, "force": False}

    init_world = RUNNER.invoke(app, ["init-world", "--scenario", "demo", "--seed", "11", "--reset"])
    assert init_world.exit_code == 0, init_world.output
    assert calls[-1] == {"scenario": "demo", "seed": 11, "reset": True, "force": False}

    init_force = RUNNER.invoke(app, ["init-world", "--seed", "13", "--force"])
    assert init_force.exit_code == 0, init_force.output
    assert calls[-1] == {"scenario": "demo", "seed": 13, "reset": False, "force": True}


def test_run_ticks_zero_exits_cleanly(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import socius_engine.cli.commands.run as run_mod

    monkeypatch.setattr(run_mod, "open_role_connections", _FakeRoleConnections)
    monkeypatch.setattr(run_mod, "get_settings", lambda: Settings(_env_file=None))

    result = RUNNER.invoke(app, ["run", "--ticks", "0", "--mock", "--out", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert "run complete" in result.output
    assert "0 ticks" in result.output
    assert "final tick" not in result.output
    assert (tmp_path / "demo-42" / "trace.jsonl").exists()


def test_run_rejects_non_positive_batch_size(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import socius_engine.cli.commands.run as run_mod

    monkeypatch.setattr(run_mod, "open_role_connections", _FakeRoleConnections)
    monkeypatch.setattr(run_mod, "get_settings", lambda: Settings(_env_file=None))

    result = RUNNER.invoke(
        app,
        ["run", "--ticks", "0", "--mock", "--out", str(tmp_path), "--batch-size", "0"],
    )
    assert result.exit_code != 0
    assert "--batch-size must be >= 1" in result.output


@pytest.mark.parametrize(
    ("batch_args", "expected_size", "expect_coordinator"),
    [
        (["--batch-size", "16"], 16, True),
        (["--batch-size", "1"], 1, False),
        ([], 16, True),
    ],
    ids=["explicit-16", "serial-1", "default-settings"],
)
def test_run_batch_size_wiring(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    batch_args: list[str],
    expected_size: int,
    expect_coordinator: bool,
) -> None:
    import socius_engine.cli.commands.run as run_mod

    monkeypatch.setattr(run_mod, "open_role_connections", _FakeRoleConnections)
    monkeypatch.setattr(run_mod, "get_settings", lambda: Settings(_env_file=None))

    created_engines: list[dict[str, Any]] = []

    class _RecordingEngine:
        def __init__(self, **kwargs: Any) -> None:
            created_engines.append(kwargs)

        async def run(self, start_tick: int, num_ticks: int) -> list[TickReport]:
            del start_tick, num_ticks
            return []

    class _RecordingBatcher:
        def __init__(self, inference: Any, *, batch_size: int = 16) -> None:
            self.inference = inference
            self.batch_size = batch_size
            batchers.append(self)

    batchers: list[_RecordingBatcher] = []
    monkeypatch.setattr(run_mod, "TickEngine", _RecordingEngine)
    monkeypatch.setattr(run_mod, "BatchCoordinator", _RecordingBatcher)

    result = RUNNER.invoke(
        app,
        ["run", "--ticks", "0", "--mock", "--out", str(tmp_path), *batch_args],
    )
    assert result.exit_code == 0, result.output
    assert len(created_engines) == 1
    engine_kwargs = created_engines[0]

    if expect_coordinator:
        assert len(batchers) == 1
        assert batchers[0].batch_size == expected_size
        assert engine_kwargs["batcher"] is batchers[0]
    else:
        assert expected_size == 1
        assert batchers == []
        assert engine_kwargs["batcher"] is None


def test_scale_scenario_is_a_deterministic_fixture() -> None:
    path = scenario_path("scale", seed=42)
    assert path.name == "scale-42.json"
    assert path.parent == REPO_ROOT / "scenarios" / "generated"
    assert path.exists()

    raw = path.read_text(encoding="utf-8")
    assert '"from"' in raw
    assert '"from_key"' not in raw

    first = load_world_fixture("scale", seed=42)
    second = load_world_fixture("scale", seed=42)
    assert first.model_dump(mode="json", by_alias=True) == second.model_dump(
        mode="json", by_alias=True
    )
    assert len(first.agents) == 200
    assert len(first.locations) == 20
    assert len(first.tasks) == 10


def test_existing_fixture_paths_load() -> None:
    demo = load_world_fixture("demo")
    from_path = load_world_fixture(str(REPO_ROOT / "world" / "demo_v1.json"))
    relative_to_repo = scenario_path("world/demo_v1.json")
    assert from_path == demo
    assert load_world_fixture("world/demo_v1.json") == demo
    assert relative_to_repo.resolve() == (REPO_ROOT / "world" / "demo_v1.json").resolve()


def test_unknown_scenario_mentions_demo_scale_and_fixture_path() -> None:
    with pytest.raises(SystemExit) as exc:
        scenario_path("does-not-exist")
    message = str(exc.value)
    assert "demo" in message
    assert "scale" in message
    assert "fixture" in message
