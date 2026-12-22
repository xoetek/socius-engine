"""D53-T1/T2: public API exports, adapter loading, protocol handshake and CLI refusal."""

from __future__ import annotations

import asyncio
import importlib
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from typer.testing import CliRunner

from socius_engine import api
from socius_engine.api import (
    ADAPTER_PROTOCOL_VERSION,
    AdapterCapabilities,
    AdapterLoadError,
    AdapterProtocolVersionMismatch,
    NullAdapter,
    ScriptedAdapter,
    adapter_loading,
    available_adapters,
    inspect_adapter,
    load_adapter,
    register_adapter,
    unregister_adapter,
    validate_adapter,
    worker,
)
from socius_engine.cli.main import app
from socius_engine.simulation import (
    AbstractEnvironmentAdapter,
    Observation,
    WorldSnapshot,
)
from socius_engine.simulation import (
    ScriptedAdapter as SimulationScriptedAdapter,
)

RUNNER = CliRunner()


class _MismatchAdapter(AbstractEnvironmentAdapter):
    capabilities = AdapterCapabilities(protocol_version="0.9")

    async def _initialize(self, world: Any, *, seed: int) -> WorldSnapshot:
        del world, seed
        return WorldSnapshot(tick=0, agents={}, locations={}, edges=())

    async def _get_observations(
        self, tick: int, *, agent_ids: Any = None
    ) -> tuple[Observation, ...]:
        del tick, agent_ids
        return ()

    async def _apply_commands(self, tick: int, commands: Any) -> list[str]:
        del tick
        return [command.correlation_id or command.agent_id for command in commands]

    async def _get_snapshot(self) -> WorldSnapshot:
        return WorldSnapshot(tick=0, agents={}, locations={}, edges=())


class _EntryAdapter(NullAdapter):
    origin = "entry-point"


def _write_host_module(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> str:
    module_name = f"d53_host_adapter_{abs(hash(str(tmp_path)))}"
    module_path = tmp_path / f"{module_name}.py"
    module_path.write_text(
        "from socius_engine.api import AdapterCapabilities\n"
        "from socius_engine.simulation import ScriptedAdapter\n"
        "\n"
        "class HostAdapter(ScriptedAdapter):\n"
        "    marker = 'host-loaded'\n"
        "\n"
        "class BadVersion(ScriptedAdapter):\n"
        "    capabilities = AdapterCapabilities(protocol_version='0.9')\n"
        "\n"
        "class NotAnAdapter:\n"
        "    pass\n"
        "\n"
        "def broken_factory():\n"
        "    raise RuntimeError('boom')\n",
        encoding="utf-8",
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    sys.modules.pop(module_name, None)
    importlib.invalidate_caches()
    return module_name


def test_public_api_pins_documented_exports() -> None:
    expected = {
        "SociusEngine",
        "create_engine",
        "seed_world",
        "run_reference_host_loop",
        "AdapterInfo",
        "AdapterLoadError",
        "ENTRY_POINT_GROUP",
        "available_adapters",
        "inspect_adapter",
        "load_adapter",
        "register_adapter",
        "unregister_adapter",
        "validate_adapter",
        "ADAPTER_PROTOCOL_VERSION",
        "AdapterCapabilities",
        "AdapterError",
        "AdapterProtocolError",
        "AdapterProtocolVersionMismatch",
        "BaseEnvironmentAdapter",
        "AbstractEnvironmentAdapter",
        "NullAdapter",
        "ScriptedAdapter",
        "Observation",
        "WorldCommand",
        "WorldSnapshot",
        "TickReport",
        "AgentTurnReport",
        "DispatchCommand",
        "AgentDecision",
    }
    assert expected <= set(api.__all__)
    for name in expected:
        assert getattr(api, name) is not None
    assert api.__doc__ and "reference host loop" in api.__doc__
    assert ADAPTER_PROTOCOL_VERSION == "1.0"
    assert api.ENTRY_POINT_GROUP == "socius_engine.adapters"


def test_builtin_adapters_resolve_and_inspect() -> None:
    assert isinstance(load_adapter(None), ScriptedAdapter)
    assert isinstance(load_adapter(""), ScriptedAdapter)
    assert isinstance(load_adapter("scripted"), ScriptedAdapter)
    assert isinstance(load_adapter("null"), NullAdapter)

    info = inspect_adapter("scripted")
    assert info.name == "scripted"
    assert info.source == "builtin"
    assert info.protocol_version == ADAPTER_PROTOCOL_VERSION
    assert info.capabilities.supports_external_events is True

    null_info = inspect_adapter(NullAdapter())
    assert null_info.name == "null"
    assert null_info.protocol_version == ADAPTER_PROTOCOL_VERSION


def test_protocol_handshake_refuses_mismatch_with_typed_error() -> None:
    adapter = _MismatchAdapter()
    with pytest.raises(AdapterProtocolVersionMismatch) as excinfo:
        load_adapter(adapter)
    assert excinfo.value.expected == "1.0"
    assert excinfo.value.actual == "0.9"
    assert "expected 1.0" in str(excinfo.value)
    assert "got 0.9" in str(excinfo.value)

    with pytest.raises(AdapterProtocolVersionMismatch):
        validate_adapter(adapter, name="bad")

    # A valid default capability set passes.
    assert isinstance(validate_adapter(ScriptedAdapter()), ScriptedAdapter)


def test_validate_adapter_rejects_non_protocol_object() -> None:
    with pytest.raises(AdapterLoadError):
        validate_adapter(object(), name="not-an-adapter")
    with pytest.raises(AdapterLoadError):
        load_adapter(object())


def test_module_class_path_loads_and_reports_clear_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    module_name = _write_host_module(tmp_path, monkeypatch)

    adapter = load_adapter(f"{module_name}:HostAdapter")
    assert isinstance(adapter, SimulationScriptedAdapter)
    assert adapter.marker == "host-loaded"  # type: ignore[attr-defined]
    info = inspect_adapter(f"{module_name}:HostAdapter")
    assert info.name == "HostAdapter"
    assert info.source == f"{module_name}:HostAdapter"
    assert info.protocol_version == ADAPTER_PROTOCOL_VERSION

    with pytest.raises(AdapterProtocolVersionMismatch):
        load_adapter(f"{module_name}:BadVersion")
    with pytest.raises(AdapterLoadError, match="does not satisfy"):
        load_adapter(f"{module_name}:NotAnAdapter")
    with pytest.raises(AdapterLoadError, match="failed to construct"):
        load_adapter(f"{module_name}:broken_factory")
    with pytest.raises(AdapterLoadError, match="no attribute"):
        load_adapter(f"{module_name}:Missing")
    with pytest.raises(AdapterLoadError, match="failed to import"):
        load_adapter("d53_no_such_module:Adapter")
    with pytest.raises(AdapterLoadError, match="invalid adapter path"):
        load_adapter(f"{module_name}:")
    with pytest.raises(AdapterLoadError, match="invalid adapter path"):
        load_adapter(":HostAdapter")
    with pytest.raises(AdapterLoadError, match="unknown adapter"):
        load_adapter("not-a-real-adapter-name")


def test_in_process_registry_register_inspect_unregister() -> None:
    name = "d53-registered-adapter"
    register_adapter(name, _EntryAdapter)
    try:
        assert name in available_adapters()
        assert isinstance(load_adapter(name), _EntryAdapter)
        info = inspect_adapter(name)
        assert info.name == name
        assert info.source == "registered"
    finally:
        assert unregister_adapter(name) is True
        assert unregister_adapter(name) is False
    assert name not in available_adapters()
    with pytest.raises(AdapterLoadError, match="unknown adapter"):
        load_adapter(name)
    with pytest.raises(ValueError):
        register_adapter("   ", _EntryAdapter)


def test_entry_point_group_resolution_precedes_builtins(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    entry = SimpleNamespace(
        name="scripted",
        value="fake_dist:Adapter",
        group=adapter_loading.ENTRY_POINT_GROUP,
        load=lambda: _EntryAdapter,
    )
    monkeypatch.setattr(adapter_loading, "_entry_points_for_group", lambda: (entry,))

    loaded = load_adapter("scripted")
    assert isinstance(loaded, _EntryAdapter)
    assert getattr(loaded, "origin", None) == "entry-point"
    info = inspect_adapter("scripted")
    assert info.source.startswith("entry_point:")
    assert "scripted" in available_adapters()


def test_cli_refuses_unknown_and_mismatched_adapter_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    unknown = RUNNER.invoke(app, ["run", "--ticks", "0", "--mock", "--adapter", "nope-adapter"])
    assert unknown.exit_code != 0
    unknown_out = unknown.output + getattr(unknown, "stderr", "")
    assert "adapter error" in unknown_out
    assert "unknown adapter" in unknown_out

    module_name = _write_host_module(tmp_path, monkeypatch)
    mismatch = RUNNER.invoke(
        app,
        ["run", "--ticks", "0", "--mock", "--adapter", f"{module_name}:BadVersion"],
    )
    assert mismatch.exit_code != 0
    mismatch_out = mismatch.output + getattr(mismatch, "stderr", "")
    assert "expected 1.0" in mismatch_out
    assert "got 0.9" in mismatch_out

    help_result = RUNNER.invoke(app, ["run", "--help"])
    assert help_result.exit_code == 0
    assert "module:Class" in help_result.output
    assert "socius_engine.adapters" in help_result.output


def test_worker_writes_ready_file_and_stops_after_max_ticks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ready = tmp_path / "worker.ready"

    class _FakeEngine:
        def __init__(self) -> None:
            self.next_tick = 0
            self.ticks: list[int] = []
            self.closed = False
            self.ready_seen_on_second_tick = False

        async def run_tick(self, tick: int | None = None) -> Any:
            effective = self.next_tick if tick is None else tick
            if effective == 1:
                self.ready_seen_on_second_tick = ready.exists()
            self.ticks.append(effective)
            self.next_tick = effective + 1
            return SimpleNamespace(tick_id=effective)

        async def close(self) -> None:
            self.closed = True

    engine = _FakeEngine()

    async def _fake_create_engine(**kwargs: Any) -> _FakeEngine:
        del kwargs
        return engine

    monkeypatch.setattr(worker, "create_engine", _fake_create_engine)
    result = asyncio.run(
        worker.run_worker(ready_file=ready, interval_ms=0, max_ticks=2, adapter="null")
    )
    assert result == 0
    assert engine.ticks == [0, 1]
    assert engine.closed is True
    assert engine.ready_seen_on_second_tick is True
    assert not ready.exists()
