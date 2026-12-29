"""D57 acceptance tests: configurable day clock (A1-A4, default-preserving A9).

Pure unit tests (no Neo4j, no provider): settings/CLI validation, the parameterised derived
clock, the wired consumers (ContextBuilder, planner, ambient cadence, S2 horizon),
TickReport/session clock handling and the society throughput day length.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

import pytest
from benchmarks.harness.metrics import society_from_reports
from pydantic import ValidationError
from typer.testing import CliRunner

import socius_engine.api.engine as api_engine
import socius_engine.cli.commands.run as cli_run
from socius_engine.api import SessionError
from socius_engine.api.adapter_loading import AdapterInfo
from socius_engine.api.engine import SociusEngine, _RecordingAdapter
from socius_engine.api.session import MANIFEST_FILE
from socius_engine.cli.main import app
from socius_engine.config import Settings
from socius_engine.domain import (
    AgentTurnReport,
    AmbientBeat,
    ErrorCode,
    System2Proposal,
    TickReport,
    TurnRejected,
    WorldFixture,
)
from socius_engine.domain.day_clock import (
    PHASE_LENGTH,
    PHASES,
    TICKS_PER_DAY,
    daily_task_key,
    day_end_tick,
    day_for,
    hour_of_day,
    is_night,
    phase_for,
    phase_window,
    plan_daily_task,
    validate_ticks_per_day,
)
from socius_engine.graph.snapshot import GraphContext, GraphNode
from socius_engine.orchestrator import ContextBuilder, EventQueue, MemorySynthesizer, TickEngine
from socius_engine.orchestrator.synthesizer import S2_CONTRACT_HINT, validated_actions_for
from socius_engine.simulation import NullAdapter
from socius_engine.telemetry import TraceWriter

ROOT = Path(__file__).resolve().parents[2]
WORLD = ROOT / "world" / "demo_v1.json"
REFS = {"agents": ["kael", "barris", "marta"], "locations": ["karczma", "rynek"]}
AGENTS = ("marta", "kael", "barris")
RUNNER = CliRunner()


@pytest.fixture(autouse=True)
def _close_stray_event_loop() -> Any:
    """CLI ``asyncio.run`` must not leak pytest-asyncio's loop (same as test_d37_cli)."""
    policy = asyncio.get_event_loop_policy()
    try:
        loop = policy.get_event_loop()
    except RuntimeError:
        loop = None
    if loop is not None and not loop.is_closed():
        loop.close()
    yield
    try:
        loop = policy.get_event_loop()
    except RuntimeError:
        loop = None
    if loop is not None and not loop.is_closed():
        loop.close()


# --------------------------------------------------------------------------- helpers


class _PlannerRepo:
    """Minimal engine repository: world state, empty signals and empty planner task rows."""

    def __init__(self, *, graph_version: int = 5) -> None:
        self.graph_version = graph_version

    async def activation_signals(self, tick: int) -> list[dict[str, Any]]:
        del tick
        return []

    async def world_state(self) -> dict[str, Any]:
        return {"tick": 0, "graph_version": self.graph_version, "seed": 1337}

    async def open_tasks(self, agent_key: str, *args: Any, **kwargs: Any) -> list[dict[str, Any]]:
        del agent_key, args, kwargs
        return []


@dataclass
class _CommitCall:
    ctx: Any
    decision: Any
    kwargs: dict[str, Any]


class _SpyGatekeeper:
    def __init__(self) -> None:
        self.calls: list[_CommitCall] = []

    async def commit_turn(self, ctx: Any, decision: Any, **kwargs: Any) -> Any:
        self.calls.append(_CommitCall(ctx=ctx, decision=decision, kwargs=dict(kwargs)))
        return SimpleNamespace(
            outcome=SimpleNamespace(
                replayed=False,
                turn_id="turn",
                graph_version_after=int(ctx.graph_version) + 1,
            )
        )


class _SealWriter:
    def __init__(self) -> None:
        self.sealed: list[int] = []

    async def seal_tick(self, tick: int) -> None:
        self.sealed.append(tick)


class _FakeRunner:
    def __init__(self, gatekeeper: Any) -> None:
        self.gatekeeper = gatekeeper

    async def run(
        self,
        agent_id: str,
        tick_id: int,
        *,
        observations: Sequence[Any] = (),
    ) -> Any:
        del tick_id, observations
        report = AgentTurnReport(agent_id=agent_id, attempts=1, degraded=False, action_type="WAIT")
        return SimpleNamespace(report=report, command=None)


def _engine(
    tmp_path: Path,
    *,
    ticks_per_day: int,
    gatekeeper: _SpyGatekeeper,
    ambient_beats: Sequence[AmbientBeat] = (),
    name: str = "trace.jsonl",
) -> TickEngine:
    return TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=TraceWriter(tmp_path / name),
        session_seed=42,
        agents=list(AGENTS),
        session_id="session",
        repository=_PlannerRepo(),
        writer=_SealWriter(),
        turn_runner=_FakeRunner(gatekeeper),
        fixture_refs=REFS,
        ambient_beats=ambient_beats,
        enable_planner=True,
        ticks_per_day=ticks_per_day,
    )


def _tick_report(
    tick: int,
    *,
    ticks_per_day: int = TICKS_PER_DAY,
    agents: tuple[AgentTurnReport, ...] = (),
) -> TickReport:
    return TickReport(
        session_id="d57",
        tick_id=tick,
        status="COMMIT",
        ticks_per_day=ticks_per_day,
        rng_seed=42,
        graph_version_before=tick,
        graph_version_after=tick,
        agents=agents,
        tick_duration_ms=tick + 1,
        trace_id=f"d57:{tick}",
        started_at=datetime(2026, 1, 1, tzinfo=UTC),
        finished_at=datetime(2026, 1, 1, tzinfo=UTC),
    )


def _ctx(*, tick: int = 10) -> GraphContext:
    nodes = tuple(
        GraphNode(key=key, label="Agent", props={"name": key.title(), "visibility": "PUBLIC"})
        for key in ("kael", "barris", "marta")
    )
    return GraphContext(
        root_key="kael",
        tick=tick,
        depth=1,
        graph_version=1,
        nodes=nodes,
        edges=(),
    )


def _proposal(payload: dict[str, Any]) -> System2Proposal:
    return System2Proposal(
        proposal_id=uuid4(),
        session_id="s",
        produced_at_tick=10,
        model_id="narrator",
        kind="TASK_CREATION",
        scope="AGENT",
        agent_id=None,
        confidence=0.5,
        summary="Narrator planuje zadanie.",
        payload=payload,
    )


def _task_payload(due_tick: int) -> dict[str, Any]:
    return {
        "title": "Przygotuj wieczerzę w karczmie",
        "assignee": "kael",
        "priority": 5,
        "due_tick": due_tick,
    }


def _facade(
    tmp_path: Path,
    *,
    ticks_per_day: int = TICKS_PER_DAY,
    days_per_year: int = 20,
    night_start_hour: int = 21,
    night_end_hour: int = 5,
) -> SociusEngine:
    fixture = WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))
    adapter = NullAdapter()
    trace = TraceWriter(tmp_path / f"facade-trace-{ticks_per_day}.jsonl")
    tick_engine = TickEngine(
        adapter=adapter,
        event_queue=EventQueue(),
        trace=trace,
        session_seed=42,
        agents=[],
        session_id="d57:unit",
        enable_planner=False,
        ticks_per_day=ticks_per_day,
        days_per_year=days_per_year,
        night_start_hour=night_start_hour,
        night_end_hour=night_end_hour,
    )
    return SociusEngine(
        settings=Settings(_env_file=None),
        fixture=fixture,
        adapter=adapter,
        adapter_info=AdapterInfo(
            name="null",
            source="builtin",
            protocol_version="1.0",
            capabilities=adapter.capabilities,
        ),
        session_id="d57:unit",
        next_tick=0,
        tick_engine=tick_engine,
        recording_adapter=_RecordingAdapter(adapter),
        trace=trace,
        seed=42,
    )


class _FakeRoles:
    def __init__(self) -> None:
        self.reader = SimpleNamespace(driver=object())
        self.writer = SimpleNamespace(driver=object())

    async def __aenter__(self) -> _FakeRoles:
        return self

    async def __aexit__(self, *exc: object) -> None:
        return None

    async def close(self) -> None:
        return None


# --------------------------------------------------------------------------- A1 config + validation


def test_clock_constants_keep_defaults_and_derived_phase_length() -> None:
    assert TICKS_PER_DAY == 20
    assert PHASE_LENGTH == 5
    assert TICKS_PER_DAY // len(PHASES) == PHASE_LENGTH
    assert Settings.model_fields["ticks_per_day"].default == 20
    assert Settings(_env_file=None).ticks_per_day == 20


@pytest.mark.parametrize("value", [4, 8, 12, 20, 40, 80, 240])
def test_ticks_per_day_accepted_values(value: int) -> None:
    assert validate_ticks_per_day(value) == value
    assert Settings(_env_file=None, ticks_per_day=value).ticks_per_day == value


@pytest.mark.parametrize(
    "value",
    [0, -4, 3, 5, 21, 241, True, False, "20", 20.0, None],
)
def test_ticks_per_day_refused_values_are_fail_closed(value: object) -> None:
    with pytest.raises(ValueError, match="ticks_per_day"):
        validate_ticks_per_day(value)
    with pytest.raises((ValidationError, ValueError)):
        Settings(_env_file=None, ticks_per_day=value)  # type: ignore[arg-type]


def test_ticks_per_day_env_is_configurable_and_invalid_env_is_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("TICKS_PER_DAY", "8")
    assert Settings(_env_file=None).ticks_per_day == 8
    assert Settings(_env_file=None, ticks_per_day=16).ticks_per_day == 16
    for raw in ("true", "5", "abc", "20.0", ""):
        monkeypatch.setenv("TICKS_PER_DAY", raw)
        with pytest.raises(ValidationError):
            Settings(_env_file=None)


async def test_create_engine_refuses_invalid_clock_before_wiring(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def _forbidden(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("create_engine must validate ticks_per_day before opening roles")

    monkeypatch.setattr(api_engine, "open_role_connections", _forbidden)
    for bad in (0, 3, 5, 21, True, "20"):
        with pytest.raises(ValueError, match="ticks_per_day"):
            await api_engine.create_engine(
                settings=Settings(_env_file=None),
                adapter="null",
                mock=True,
                trace_path=tmp_path / "bad-trace.jsonl",
                ticks_per_day=bad,  # type: ignore[arg-type]
            )


async def test_create_engine_wires_clock_override_or_settings_into_components(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(api_engine, "open_role_connections", lambda *a, **k: _FakeRoles())
    monkeypatch.setattr(api_engine, "GraphRepository", lambda *a, **k: SimpleNamespace())
    monkeypatch.setattr(api_engine, "Writer", lambda *a, **k: SimpleNamespace())

    engine = await api_engine.create_engine(
        settings=Settings(_env_file=None, batch_size=1, ticks_per_day=12),
        adapter="null",
        mock=True,
        trace_path=tmp_path / "api-12.jsonl",
    )
    try:
        assert engine.ticks_per_day == 12
        assert engine.tick_engine.ticks_per_day == 12
        assert engine._profile_snapshot()["ticks_per_day"] == 12
        assert engine.tick_engine.turn_runner.context_builder.ticks_per_day == 12
    finally:
        await engine.close()

    override = await api_engine.create_engine(
        settings=Settings(_env_file=None, batch_size=1, ticks_per_day=12),
        adapter="null",
        mock=True,
        trace_path=tmp_path / "api-8.jsonl",
        ticks_per_day=8,
    )
    try:
        assert override.ticks_per_day == 8
        assert override._profile_snapshot()["ticks_per_day"] == 8
    finally:
        await override.close()


def test_cli_run_exposes_and_validates_ticks_per_day(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    help_result = RUNNER.invoke(app, ["run", "--help"])
    assert help_result.exit_code == 0
    assert "--ticks-per-day" in help_result.output

    def _forbidden(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("CLI must validate --ticks-per-day before opening roles")

    monkeypatch.setattr(cli_run, "open_role_connections", _forbidden)
    bad = RUNNER.invoke(
        app,
        ["run", "--mock", "--ticks", "0", "--out", str(tmp_path / "out"), "--ticks-per-day", "5"],
    )
    assert bad.exit_code != 0
    assert "ticks_per_day" in bad.output

    monkeypatch.setattr(cli_run, "open_role_connections", lambda *a, **k: _FakeRoles())
    monkeypatch.setattr(cli_run, "GraphRepository", lambda *a, **k: SimpleNamespace())
    monkeypatch.setattr(cli_run, "Writer", lambda *a, **k: SimpleNamespace())
    captured: dict[str, Any] = {}
    original_engine = cli_run.TickEngine

    class _SpyEngine(original_engine):
        def __init__(self, **kwargs: Any) -> None:
            captured["ticks_per_day"] = kwargs.get("ticks_per_day")
            super().__init__(**kwargs)

    monkeypatch.setattr(cli_run, "TickEngine", _SpyEngine)
    ok = RUNNER.invoke(
        app,
        ["run", "--mock", "--ticks", "0", "--out", str(tmp_path / "out"), "--ticks-per-day", "8"],
    )
    assert ok.exit_code == 0, ok.output
    assert captured["ticks_per_day"] == 8


# --------------------------------------------------------------------------- A2 parameterised clock


@pytest.mark.parametrize("ticks_per_day", [4, 12, 20, 40])
def test_derived_clock_is_parameterised_and_phases_fill_the_day(ticks_per_day: int) -> None:
    phase_length = ticks_per_day // len(PHASES)
    assert day_for(0, ticks_per_day=ticks_per_day) == 1
    assert day_for(ticks_per_day - 1, ticks_per_day=ticks_per_day) == 1
    assert day_for(ticks_per_day, ticks_per_day=ticks_per_day) == 2

    seen: list[str] = []
    for tick in range(ticks_per_day):
        phase = phase_for(tick, ticks_per_day=ticks_per_day)
        assert phase in PHASES
        start, end = phase_window(tick, ticks_per_day=ticks_per_day)
        assert start <= tick <= end
        assert end - start + 1 == phase_length
        assert start == (tick // phase_length) * phase_length
        if not seen or seen[-1] != phase:
            seen.append(phase)
    assert tuple(seen) == PHASES
    # The last tick of the day never raises and belongs to the last phase.
    assert phase_for(ticks_per_day - 1, ticks_per_day=ticks_per_day) == PHASES[-1]
    assert phase_window(ticks_per_day - 1, ticks_per_day=ticks_per_day) == (
        ticks_per_day - phase_length,
        ticks_per_day - 1,
    )
    assert day_end_tick(1, ticks_per_day=ticks_per_day) == ticks_per_day - 1
    assert day_end_tick(2, ticks_per_day=ticks_per_day) == 2 * ticks_per_day - 1


def test_day_end_tick_rejects_bad_day_and_clock() -> None:
    with pytest.raises(ValueError):
        day_end_tick(0)
    with pytest.raises(ValueError):
        day_end_tick(True)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="ticks_per_day"):
        day_end_tick(1, ticks_per_day=5)


@pytest.mark.parametrize("ticks_per_day", [4, 12, 20, 40])
def test_plan_daily_task_uses_configured_day_and_due_tick(ticks_per_day: int) -> None:
    plans = [
        plan
        for agent in sorted(REFS["agents"])
        if (plan := plan_daily_task(42, 2, agent, REFS, ticks_per_day=ticks_per_day)) is not None
    ]
    assert plans
    for plan in plans:
        assert plan.day == 2
        assert plan.task_key == daily_task_key(2, plan.assignee)
        assert (
            plan.due_tick == day_end_tick(2, ticks_per_day=ticks_per_day) == (2 * ticks_per_day - 1)
        )


def test_default_tables_are_unchanged() -> None:
    assert day_for(0) == 1
    assert day_for(19) == 1
    assert day_for(20) == 2
    assert phase_for(0) == "rano"
    assert phase_for(4) == "rano"
    assert phase_for(5) == "poludnie"
    assert phase_for(10) == "wieczor"
    assert phase_for(15) == "noc"
    assert phase_for(19) == "noc"
    assert phase_window(19) == (15, 19)
    assert phase_window(20) == (20, 24)
    assert day_end_tick(1) == 19


# --------------------------------------------------------------------------- A3 wired consumers


@pytest.mark.parametrize("ticks_per_day", [4, 8, 12, 20, 40])
def test_context_builder_renders_configured_day_and_phase(ticks_per_day: int) -> None:
    builder = ContextBuilder(budget_tokens=1200, ticks_per_day=ticks_per_day)
    assert builder.ticks_per_day == ticks_per_day
    for tick in (0, ticks_per_day - 1, ticks_per_day, ticks_per_day + ticks_per_day // 4):
        built = builder.build(_ctx(tick=tick), agent_key="kael")
        expected = (
            f"DZIEN {day_for(tick, ticks_per_day=ticks_per_day)} | "
            f"faza={phase_for(tick, ticks_per_day=ticks_per_day)} | "
            f"godzina={hour_of_day(tick, ticks_per_day=ticks_per_day)} | "
            f"noc={'tak' if is_night(tick, ticks_per_day=ticks_per_day) else 'nie'}"
        )
        assert built.text.splitlines()[1] == expected
        assert built.sections["AGENT"][0] == expected
    # Default builder keeps the pinned line byte-identical.
    assert (
        "DZIEN 1 | faza=rano | godzina=0 | noc=tak"
        in ContextBuilder(budget_tokens=1200).build(_ctx(tick=0), agent_key="kael").text
    )


async def test_planner_fires_only_on_configured_day_boundaries(
    tmp_path: Path,
) -> None:
    for ticks_per_day in (4, 8, 12, 20, 40):
        gatekeeper = _SpyGatekeeper()
        engine = _engine(
            tmp_path,
            ticks_per_day=ticks_per_day,
            gatekeeper=gatekeeper,
            name=f"boundary-{ticks_per_day}.jsonl",
        )
        try:
            report = await engine.run_tick(ticks_per_day)  # day 2 boundary
        finally:
            engine.trace.close()
        assert report.ticks_per_day == ticks_per_day
        expected_plans = [
            plan
            for agent in sorted(REFS["agents"])
            if (plan := plan_daily_task(42, 2, agent, REFS, ticks_per_day=ticks_per_day))
            is not None
        ]
        assert expected_plans
        assert len(gatekeeper.calls) == 1
        call = gatekeeper.calls[0]
        assert call.decision.agent_id == "planner"
        assert call.decision.tick_id == ticks_per_day
        actions = call.kwargs["actions"]
        assert [action.params["task_key"] for action in actions] == [
            f"daily:2:{plan.assignee}:0" for plan in expected_plans
        ]
        assert [action.params["due_tick"] for action in actions] == [
            day_end_tick(2, ticks_per_day=ticks_per_day) for _ in expected_plans
        ]

        for tick in (1, ticks_per_day - 1, ticks_per_day + 1):
            gate = _SpyGatekeeper()
            off = _engine(
                tmp_path,
                ticks_per_day=ticks_per_day,
                gatekeeper=gate,
                name=f"nonboundary-{ticks_per_day}-{tick}.jsonl",
            )
            try:
                await off.run_tick(tick)
            finally:
                off.trace.close()
            assert gate.calls == [], (ticks_per_day, tick)


async def test_ambient_cadence_is_derived_from_ticks_per_day(tmp_path: Path) -> None:
    beats = (AmbientBeat(text="Deszcz pada nad karczmą.", location="karczma"),)
    cases = (
        # (ticks_per_day, fires, does_not_fire)
        (20, 7, 5),
        (40, 12, 7),
        (12, 5, 3),
    )
    for ticks_per_day, fires_tick, quiet_tick in cases:
        for tick, expect_beat in ((fires_tick, True), (quiet_tick, False)):
            gate = _SpyGatekeeper()
            engine = _engine(
                tmp_path,
                ticks_per_day=ticks_per_day,
                gatekeeper=gate,
                ambient_beats=beats,
                name=f"ambient-{ticks_per_day}-{tick}.jsonl",
            )
            try:
                await engine.run_tick(tick)
            finally:
                engine.trace.close()
            world_calls = [c for c in gate.calls if c.decision.agent_id == "world"]
            assert bool(world_calls) is expect_beat, (ticks_per_day, tick)
            if expect_beat:
                assert world_calls[0].kwargs["actions"][0].kind == "ambient_beat"
                assert world_calls[0].kwargs["actions"][0].params == {
                    "summary": "Deszcz pada nad karczmą.",
                    "location_key": "karczma",
                }


async def test_s2_contract_hint_renders_configured_horizon_and_default_stays_identical() -> None:
    assert "1..20>" in S2_CONTRACT_HINT
    assert S2_CONTRACT_HINT == (
        "\n\nKontrakt (dokładnie te pola, bez dodatkowych):\n"
        '{"schema_version":"1.0","proposal_id":"<uuid>","session_id":"<id>","produced_at_tick":0,'
        '"model_id":"narrator","kind":"REFLECTION|RELATIONSHIP_DELTA|TASK_CREATION",'
        '"scope":"AGENT","agent_id":"<dokładny klucz bieżącego agenta, bez prefiksu a:>",'
        '"confidence":0.0,"summary":"<jedno zdanie, <=400 znaków>","evidence_keys":["f_..."],'
        '"status":"PROPOSED","payload":{}}\n'
        'Zasady: kind=TRUTH_FACT jest zabronione; scope wyłącznie "AGENT" (WORLD jest odrzucane); '
        "agent_id to dokładny klucz bieżącego agenta z kontekstu (bez prefiksu a:); "
        "nie dodawaj pól takich jak type, action, target, expected_effects; "
        "evidence_keys opcjonalne (puste dozwolone), ale każdy podany klucz musi być dokładnym kluczem "
        "węzła obecnym w kontekście S2 (bez prefiksów a:/i:/l:), inaczej E_EVIDENCE_UNRESOLVED; "
        "nigdy nie wymyślaj kluczy. Pole summary ma najwyżej 400 znaków (dłuższe jest przycinane "
        "z wielokropkiem …). REFLECTION: payload pominięty lub {}. "
        'RELATIONSHIP_DELTA payload: {"target_key":"<dokładny klucz węzła Agent z kontekstu, bez a:>",'
        '"trust_delta":-1..1,"affinity_delta":-1..1,"reason":"<tekst <=400 znaków>"}. '
        'TASK_CREATION payload: {"title":"<krótki tytuł, max 80>",'
        '"assignee":"<agent z kontekstu, np. a:agent_0001>","priority":0-10,'
        '"due_tick":<bieżący tick + 1..20>}; co najwyżej jedno otwarte zadanie narratora na agenta.'
    )

    class _NoSchema:
        async def probe(self) -> Any:
            return SimpleNamespace(supports_json_schema=False)

    def _synth(ticks_per_day: int) -> MemorySynthesizer:
        return MemorySynthesizer(
            repository=SimpleNamespace(),  # type: ignore[arg-type]
            gatekeeper=SimpleNamespace(),  # type: ignore[arg-type]
            inference=_NoSchema(),  # type: ignore[arg-type]
            session_id="d57",
            ticks_per_day=ticks_per_day,
        )

    assert await _synth(20)._contract_hint() == S2_CONTRACT_HINT
    hinted = await _synth(8)._contract_hint()
    assert "1..8>" in hinted
    assert "1..20>" not in hinted
    awaited = await _synth(40)._contract_hint()
    assert "1..40>" in awaited


def test_s2_due_tick_horizon_uses_configured_day_length() -> None:
    ctx = _ctx(tick=10)
    for ticks_per_day in (8, 40):
        accepted = validated_actions_for(
            _proposal(_task_payload(10 + ticks_per_day)),
            ctx=ctx,
            agent_key="kael",
            ticks_per_day=ticks_per_day,
        )
        assert accepted[0].params["due_tick"] == 10 + ticks_per_day
        with pytest.raises(TurnRejected) as exc:
            validated_actions_for(
                _proposal(_task_payload(10 + ticks_per_day + 1)),
                ctx=ctx,
                agent_key="kael",
                ticks_per_day=ticks_per_day,
            )
        assert exc.value.code is ErrorCode.E_SCHEMA_TYPE
    # Default remains 20: 30 accepted, 31 refused.
    assert (
        validated_actions_for(_proposal(_task_payload(30)), ctx=ctx, agent_key="kael")[0].params[
            "due_tick"
        ]
        == 30
    )
    with pytest.raises(TurnRejected):
        validated_actions_for(_proposal(_task_payload(31)), ctx=ctx, agent_key="kael")


@pytest.mark.parametrize("ticks_per_day", [8, 40])
def test_society_throughput_divides_by_the_reports_clock(ticks_per_day: int) -> None:
    turns = 2 * ticks_per_day
    agents = (
        AgentTurnReport(agent_id="kael", attempts=1, degraded=False, action_type="SPEAK_TO"),
        AgentTurnReport(agent_id="barris", attempts=1, degraded=False, action_type="WAIT"),
    )
    reports = [
        _tick_report(tick, ticks_per_day=ticks_per_day, agents=agents) for tick in range(turns)
    ]
    society = society_from_reports(
        reports, evaluation={"turns": turns, "verified_task_closures": 4}
    )
    assert society["turns_per_tick"] == 1.0
    assert society["task_throughput_detail"] == {
        "completed_tasks": 4,
        "completed_tasks_source": "verified_task_closures",
        "world_days": 2.0,
        "ticks_per_world_day": ticks_per_day,
    }
    assert society["task_throughput_per_world_day"] == 2.0


# --------------------------------------------------------------------------- A4/A9 report + session


def test_tick_report_ticks_per_day_is_additive_and_digest_excluded() -> None:
    default = _tick_report(0)
    assert default.ticks_per_day == TICKS_PER_DAY
    assert default.deterministic_digest() == _tick_report(0, ticks_per_day=8).deterministic_digest()
    assert (
        default.deterministic_digest() == _tick_report(0, ticks_per_day=40).deterministic_digest()
    )
    # Changing a digest-covered field still changes the digest.
    tampered = _tick_report(0).model_copy(update={"tick_id": 1})
    assert tampered.deterministic_digest() != default.deterministic_digest()


async def test_session_profile_carries_clock_and_rewind_refuses_clock_mismatch_before_reset(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine20 = _facade(tmp_path / "at20", ticks_per_day=20)
    try:
        await engine20.step()
        bundle_dir = tmp_path / "bundle"
        await engine20.save_session(bundle_dir)
        manifest = json.loads((bundle_dir / MANIFEST_FILE).read_text(encoding="utf-8"))
        assert manifest["profile"]["ticks_per_day"] == 20
    finally:
        await engine20.close()

    reset_calls: list[str] = []

    async def _spy_reset(*args: Any, **kwargs: Any) -> None:
        reset_calls.append("reset")
        raise AssertionError("rewind must refuse the clock mismatch before any world reset")

    monkeypatch.setattr(api_engine, "reset_world", _spy_reset)

    engine8 = _facade(tmp_path / "at8", ticks_per_day=8)
    try:
        with pytest.raises(SessionError, match="ticks_per_day"):
            await engine8.rewind(0, session_dir=bundle_dir)
    finally:
        await engine8.close()
    assert reset_calls == []


# --------------------------------------------------------------------------- D96 config


def test_d96_settings_defaults_accepted_and_refused_values() -> None:
    from socius_engine.domain.day_clock import (
        validate_days_per_year,
        validate_night_window,
    )

    defaults = Settings(_env_file=None)
    assert Settings.model_fields["days_per_year"].default == 20
    assert Settings.model_fields["night_start_hour"].default == 21
    assert Settings.model_fields["night_end_hour"].default == 5
    assert (defaults.days_per_year, defaults.night_start_hour, defaults.night_end_hour) == (
        20,
        21,
        5,
    )
    for value in (4, 8, 12, 20, 40, 400):
        assert validate_days_per_year(value) == value
        settings = Settings(_env_file=None, days_per_year=value)
        assert settings.days_per_year == value
    for value in (0, 3, 5, 401, -4, True, False, "20", 20.0, None):
        with pytest.raises(ValueError, match="days_per_year"):
            validate_days_per_year(value)
        with pytest.raises((ValidationError, ValueError)):
            Settings(_env_file=None, days_per_year=value)  # type: ignore[arg-type]
    assert validate_night_window(21, 5) == (21, 5)
    assert validate_night_window(0, 6) == (0, 6)
    assert (Settings(_env_file=None, night_start_hour=22).night_start_hour) == 22
    for start, end in ((5, 5), (-1, 5), (21, 24), (True, 5), ("21", 5)):
        with pytest.raises(ValueError, match="night"):
            validate_night_window(start, end)  # type: ignore[arg-type]
        with pytest.raises((ValidationError, ValueError)):
            Settings(_env_file=None, night_start_hour=start, night_end_hour=end)  # type: ignore[arg-type]


def test_d96_env_and_dotenv_decode_days_per_year_and_night_window(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("DAYS_PER_YEAR", "8")
    monkeypatch.setenv("NIGHT_START_HOUR", "22")
    monkeypatch.setenv("NIGHT_END_HOUR", "6")
    settings = Settings(_env_file=None)
    assert (settings.days_per_year, settings.night_start_hour, settings.night_end_hour) == (
        8,
        22,
        6,
    )
    assert Settings(_env_file=None, days_per_year=40).days_per_year == 40
    for raw in ("true", "3", "5", "401", "abc", "20.0", ""):
        monkeypatch.setenv("DAYS_PER_YEAR", raw)
        with pytest.raises(ValidationError):
            Settings(_env_file=None)
    monkeypatch.setenv("DAYS_PER_YEAR", "20")
    for name, raw in (
        ("NIGHT_START_HOUR", "24"),
        ("NIGHT_END_HOUR", "-1"),
        ("NIGHT_START_HOUR", "abc"),
    ):
        monkeypatch.setenv(name, raw)
        with pytest.raises(ValidationError):
            Settings(_env_file=None)
    monkeypatch.setenv("NIGHT_START_HOUR", "21")
    monkeypatch.setenv("NIGHT_END_HOUR", "21")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)
    monkeypatch.delenv("DAYS_PER_YEAR", raising=False)
    monkeypatch.delenv("NIGHT_START_HOUR", raising=False)
    monkeypatch.delenv("NIGHT_END_HOUR", raising=False)
    env_file = tmp_path / ".env.d96"
    env_file.write_text(
        "DAYS_PER_YEAR=12\nNIGHT_START_HOUR=20\nNIGHT_END_HOUR=6\n", encoding="utf-8"
    )
    from_file = Settings(_env_file=env_file)
    assert (from_file.days_per_year, from_file.night_start_hour, from_file.night_end_hour) == (
        12,
        20,
        6,
    )


async def test_d96_create_engine_refuses_invalid_calendar_before_wiring(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def _forbidden(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("create_engine must validate the calendar before opening roles")

    monkeypatch.setattr(api_engine, "open_role_connections", _forbidden)
    for bad in (0, 3, 5, 401, True, "20"):
        with pytest.raises(ValueError, match="days_per_year"):
            await api_engine.create_engine(
                settings=Settings(_env_file=None),
                adapter="null",
                mock=True,
                trace_path=tmp_path / "bad-calendar.jsonl",
                days_per_year=bad,  # type: ignore[arg-type]
            )
    for start, end in ((5, 5), (24, 5), (21, -1)):
        with pytest.raises(ValueError, match="night"):
            await api_engine.create_engine(
                settings=Settings(_env_file=None),
                adapter="null",
                mock=True,
                trace_path=tmp_path / "bad-night.jsonl",
                night_start_hour=start,
                night_end_hour=end,
            )


async def test_d96_create_engine_wires_calendar_override_or_settings(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(api_engine, "open_role_connections", lambda *a, **k: _FakeRoles())
    monkeypatch.setattr(api_engine, "GraphRepository", lambda *a, **k: SimpleNamespace())
    monkeypatch.setattr(api_engine, "Writer", lambda *a, **k: SimpleNamespace())

    from_settings = await api_engine.create_engine(
        settings=Settings(
            _env_file=None,
            batch_size=1,
            days_per_year=8,
            night_start_hour=22,
            night_end_hour=6,
        ),
        adapter="null",
        mock=True,
        trace_path=tmp_path / "api-calendar-settings.jsonl",
    )
    try:
        assert from_settings.days_per_year == 8
        assert from_settings.night_start_hour == 22
        assert from_settings.night_end_hour == 6
        assert from_settings.clock_config.ticks_per_day == 20
        assert from_settings.clock_config.days_per_year == 8
        profile = from_settings._profile_snapshot()
        assert (
            profile["days_per_year"],
            profile["night_start_hour"],
            profile["night_end_hour"],
        ) == (
            8,
            22,
            6,
        )
    finally:
        await from_settings.close()

    override = await api_engine.create_engine(
        settings=Settings(
            _env_file=None,
            batch_size=1,
            days_per_year=8,
            night_start_hour=22,
            night_end_hour=6,
        ),
        adapter="null",
        mock=True,
        trace_path=tmp_path / "api-calendar-override.jsonl",
        days_per_year=40,
        night_start_hour=23,
        night_end_hour=4,
    )
    try:
        assert override.tick_engine.days_per_year == 40
        assert override.clock_config.days_per_year == 40
        assert override.clock_config.night_start_hour == 23
        assert override.clock_config.night_end_hour == 4
    finally:
        await override.close()


def test_d96_cli_run_exposes_and_validates_days_per_year(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    help_result = RUNNER.invoke(app, ["run", "--help"])
    assert help_result.exit_code == 0
    assert "--days-per-year" in help_result.output
    assert "--night-start-hour" in help_result.output
    assert "--night-end-hour" in help_result.output

    def _forbidden(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("CLI must validate the calendar before opening roles")

    monkeypatch.setattr(cli_run, "open_role_connections", _forbidden)
    bad = RUNNER.invoke(
        app,
        [
            "run",
            "--mock",
            "--ticks",
            "0",
            "--out",
            str(tmp_path / "out"),
            "--days-per-year",
            "5",
        ],
    )
    assert bad.exit_code != 0
    assert "days_per_year" in bad.output
    bad_night = RUNNER.invoke(
        app,
        [
            "run",
            "--mock",
            "--ticks",
            "0",
            "--out",
            str(tmp_path / "out"),
            "--night-start-hour",
            "21",
            "--night-end-hour",
            "21",
        ],
    )
    assert bad_night.exit_code != 0
    assert "night" in bad_night.output

    monkeypatch.setattr(cli_run, "open_role_connections", lambda *a, **k: _FakeRoles())
    monkeypatch.setattr(cli_run, "GraphRepository", lambda *a, **k: SimpleNamespace())
    monkeypatch.setattr(cli_run, "Writer", lambda *a, **k: SimpleNamespace())
    captured: dict[str, Any] = {}
    original_engine = cli_run.TickEngine

    class _SpyEngine(original_engine):
        def __init__(self, **kwargs: Any) -> None:
            captured["days_per_year"] = kwargs.get("days_per_year")
            captured["night_start_hour"] = kwargs.get("night_start_hour")
            captured["night_end_hour"] = kwargs.get("night_end_hour")
            super().__init__(**kwargs)

    monkeypatch.setattr(cli_run, "TickEngine", _SpyEngine)
    ok = RUNNER.invoke(
        app,
        [
            "run",
            "--mock",
            "--ticks",
            "0",
            "--out",
            str(tmp_path / "out"),
            "--days-per-year",
            "40",
            "--night-start-hour",
            "22",
            "--night-end-hour",
            "6",
        ],
    )
    assert ok.exit_code == 0, ok.output
    assert captured == {
        "days_per_year": 40,
        "night_start_hour": 22,
        "night_end_hour": 6,
    }


async def test_d96_session_profile_pins_calendar_and_rewind_refuses_mismatch_before_reset(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = _facade(
        tmp_path / "calendar",
        ticks_per_day=8,
        days_per_year=4,
        night_start_hour=22,
        night_end_hour=6,
    )
    try:
        await engine.step()
        bundle_dir = tmp_path / "calendar-bundle"
        await engine.save_session(bundle_dir)
        manifest = json.loads((bundle_dir / MANIFEST_FILE).read_text(encoding="utf-8"))
        assert manifest["profile"]["days_per_year"] == 4
        assert manifest["profile"]["night_start_hour"] == 22
        assert manifest["profile"]["night_end_hour"] == 6
    finally:
        await engine.close()

    reset_calls: list[str] = []

    async def _spy_reset(*args: Any, **kwargs: Any) -> None:
        reset_calls.append("reset")
        raise AssertionError("rewind must refuse the calendar mismatch before any world reset")

    monkeypatch.setattr(api_engine, "reset_world", _spy_reset)

    for kwargs, match in (
        ({"days_per_year": 8}, "days_per_year"),
        ({"night_start_hour": 23, "night_end_hour": 6}, "night"),
        ({"night_start_hour": 22, "night_end_hour": 5}, "night"),
    ):
        mismatched = _facade(
            tmp_path / f"calendar-mismatch-{match}-{len(reset_calls)}",
            ticks_per_day=8,
            days_per_year=kwargs.get("days_per_year", 4),
            night_start_hour=kwargs.get("night_start_hour", 22),
            night_end_hour=kwargs.get("night_end_hour", 6),
        )
        try:
            with pytest.raises(SessionError, match=match):
                await mismatched.rewind(0, session_dir=bundle_dir)
        finally:
            await mismatched.close()
    assert reset_calls == []
