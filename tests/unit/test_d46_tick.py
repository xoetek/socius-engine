"""D46-T2 unit tests: ambient cadence, deterministic pick and namespace wiring."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from socius_engine.domain import AmbientBeat, WorldFixture
from socius_engine.orchestrator import EventQueue, TickEngine
from socius_engine.orchestrator import tick_engine as tick_engine_module
from socius_engine.orchestrator.tick_engine import AMBIENT_LEASE_OWNER, AMBIENT_TURN_NAMESPACE
from socius_engine.simulation import NullAdapter, derive_seed, make_rng
from socius_engine.telemetry import TraceWriter

BEATS = (
    AmbientBeat(text="Deszcz pada nad karczmą.", location="karczma"),
    AmbientBeat(text="Kupcy wołają na rynku.", location="rynek"),
    AmbientBeat(text="Wiatr niesie zapach chleba.", location="karczma"),
)


class _Repo:
    async def activation_signals(self, tick: int) -> list[dict[str, Any]]:
        return []

    async def world_state(self) -> dict[str, Any]:
        return {"graph_version": 7}


class _Writer:
    async def seal_tick(self, tick: int) -> None:
        return None


class _SpyGate:
    def __init__(self) -> None:
        self.calls: list[tuple[Any, Any, dict[str, Any]]] = []

    async def commit_turn(self, ctx: Any, decision: Any, **kwargs: Any) -> Any:
        self.calls.append((ctx, decision, kwargs))
        return SimpleNamespace(replayed=False)


class _RunnerWithGate:
    def __init__(self, gate: _SpyGate) -> None:
        self.gatekeeper = gate


def _engine(
    tmp_path: Path,
    beats: tuple[AmbientBeat, ...],
    *,
    seed: int = 42,
    name: str = "trace.jsonl",
) -> tuple[TickEngine, _SpyGate]:
    gate = _SpyGate()
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=TraceWriter(tmp_path / name),
        session_seed=seed,
        agents=[],
        session_id="d46:world",
        repository=_Repo(),
        writer=_Writer(),
        turn_runner=_RunnerWithGate(gate),
        ambient_beats=beats,
        enable_planner=False,
    )
    return engine, gate


def _expected_beat(seed: int, tick: int) -> AmbientBeat:
    return make_rng(derive_seed(seed, tick, "ambient")).choice(BEATS)


async def test_ambient_commits_only_on_cadence_ticks_through_world_namespace(tmp_path: Path):
    engine, gate = _engine(tmp_path, BEATS)
    try:
        for tick in (0, 1, 2, 3, 4):
            await engine.run_tick(tick)
        assert len(gate.calls) == 1
        ctx, decision, kwargs = gate.calls[0]
        expected = _expected_beat(42, 2)
        assert ctx.root_key == "world" and ctx.tick == 2 and ctx.graph_version == 7
        assert decision.agent_id == "world" and decision.tick_id == 2
        assert kwargs["strict_graph_version"] is False
        assert kwargs["turn_namespace"] == AMBIENT_TURN_NAMESPACE == "world"
        assert kwargs["lease_owner"] == AMBIENT_LEASE_OWNER == "world-worker"
        action = kwargs["actions"][0]
        assert action.kind == "ambient_beat"
        assert action.params == {"summary": expected.text, "location_key": expected.location}

        await engine.run_tick(7)
        assert len(gate.calls) == 2
        second_expected = _expected_beat(42, 7)
        assert gate.calls[1][2]["actions"][0].params == {
            "summary": second_expected.text,
            "location_key": second_expected.location,
        }
    finally:
        engine.trace.close()


async def test_ambient_pick_and_decision_ids_are_deterministic_across_runs(tmp_path: Path):
    first_engine, first_gate = _engine(tmp_path, BEATS, name="a.jsonl")
    second_engine, second_gate = _engine(tmp_path, BEATS, name="b.jsonl")
    try:
        await first_engine.run_tick(2)
        await second_engine.run_tick(2)
    finally:
        first_engine.trace.close()
        second_engine.trace.close()
    first_ctx, first_decision, first_kwargs = first_gate.calls[0]
    second_ctx, second_decision, second_kwargs = second_gate.calls[0]
    assert first_kwargs["actions"][0].params == second_kwargs["actions"][0].params
    assert str(first_decision.decision_id) == str(second_decision.decision_id)
    assert str(first_decision.context_id) == str(second_decision.context_id)
    assert first_ctx.graph_version == second_ctx.graph_version
    assert first_decision.decision_id.version == 4


async def test_empty_ambient_list_emits_nothing(tmp_path: Path):
    engine, gate = _engine(tmp_path, ())
    try:
        await engine.run_tick(2)
        await engine.run_tick(7)
    finally:
        engine.trace.close()
    assert gate.calls == []
    assert engine.ambient_errors == []


def test_engine_takes_ambient_beats_from_an_explicit_fixture_object(tmp_path: Path):
    raw = json.loads(
        (Path(__file__).resolve().parents[2] / "world" / "demo_v1.json").read_text(encoding="utf-8")
    )
    raw["ambient_beats"] = [
        {"text": "Deszcz pada nad karczmą.", "location": "karczma"},
        {"text": "Kupcy wołają na rynku.", "location": "rynek"},
    ]
    fixture = WorldFixture.model_validate(raw)
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=TraceWriter(tmp_path / "fixture.jsonl"),
        session_seed=42,
        agents=[],
        session_id="d46:fixture",
        fixture_refs=fixture,
    )
    engine.trace.close()
    assert engine.ambient_beats == tuple(fixture.ambient_beats)


def test_production_default_loads_tracked_demo_fixture_beats(tmp_path: Path):
    raw = json.loads(
        (Path(__file__).resolve().parents[2] / "world" / "demo_v1.json").read_text(encoding="utf-8")
    )
    fixture = WorldFixture.model_validate(raw)
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=TraceWriter(tmp_path / "tracked-demo.jsonl"),
        session_seed=42,
        agents=[agent.key for agent in fixture.agents],
        session_id="d46:tracked-demo",
    )
    engine.trace.close()
    assert 4 <= len(engine.ambient_beats) <= 6
    assert engine.ambient_beats == tuple(fixture.ambient_beats)


def test_default_demo_beats_apply_only_to_the_demo_roster(tmp_path: Path, monkeypatch: Any):
    raw = json.loads(
        (Path(__file__).resolve().parents[2] / "world" / "demo_v1.json").read_text(encoding="utf-8")
    )
    raw["ambient_beats"] = [{"text": "Deszcz pada.", "location": "karczma"}]
    fixture_path = tmp_path / "demo.json"
    fixture_path.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(tick_engine_module, "_DEMO_FIXTURE_PATH", fixture_path)

    demo = TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=TraceWriter(tmp_path / "demo.jsonl"),
        session_seed=42,
        agents=["kael", "barris", "marta"],
        session_id="d46:demo",
    )
    demo.trace.close()
    assert [beat.text for beat in demo.ambient_beats] == ["Deszcz pada."]

    other = TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=TraceWriter(tmp_path / "other.jsonl"),
        session_seed=42,
        agents=["agent_0000", "agent_0001"],
        session_id="d46:other",
    )
    other.trace.close()
    assert other.ambient_beats == ()

    # Explicit fixture refs without ambient_beats mean an empty list, not demo fallback.
    explicit = TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=TraceWriter(tmp_path / "explicit.jsonl"),
        session_seed=42,
        agents=["kael", "barris", "marta"],
        session_id="d46:explicit",
        fixture_refs={"agents": ["kael", "barris", "marta"], "locations": ["karczma"]},
    )
    explicit.trace.close()
    assert explicit.ambient_beats == ()
