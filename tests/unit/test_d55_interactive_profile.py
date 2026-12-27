"""D55 unit tests: host-paced ingress, interactive profile, session bundle and save/rewind rules."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import UUID

import pytest

from socius_engine.api import SessionError, SessionIntegrityError
from socius_engine.api.adapter_loading import AdapterInfo
from socius_engine.api.engine import SociusEngine, _RecordingAdapter
from socius_engine.api.session import (
    DECISIONS_FILE,
    EXTERNAL_EVENTS_FILE,
    MANIFEST_FILE,
    SESSION_BUNDLE_VERSION,
    TRACE_FILE,
    SessionManifest,
    SessionTickDigest,
    fixture_sha256,
    prompt_manifest_sha256,
    read_session_bundle,
    write_session_bundle,
)
from socius_engine.config import Settings
from socius_engine.domain import (
    AgentDecision,
    AgentTurnReport,
    ExternalEventRecord,
    TickReport,
    WaitAction,
    WorldFixture,
)
from socius_engine.graph.snapshot import GraphContext, GraphNode
from socius_engine.inference import InferenceCapabilities, InferenceOutcome
from socius_engine.orchestrator import (
    ActionExecutor,
    EventQueue,
    TickEngine,
    TurnRunner,
)
from socius_engine.orchestrator.tick_engine import EXTERNAL_EVENT_EPOCH
from socius_engine.orchestrator.turn import INTERACTIVE_MAX_ATTEMPTS, MAX_ATTEMPTS
from socius_engine.simulation import (
    AbstractEnvironmentAdapter,
    NullAdapter,
    deterministic_uuid,
)
from socius_engine.telemetry import TraceWriter

ROOT = Path(__file__).resolve().parents[2]
WORLD = ROOT / "world" / "demo_v1.json"
SESSION = "d55:unit"


def _fixture() -> WorldFixture:
    return WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))


def _canonical(session_id: str, tick_id: int, ordinal: int, row: Mapping[str, Any]) -> str:
    summary = str(row.get("summary") or "")
    raw_targets = row.get("target_ids") or ()
    if isinstance(raw_targets, str):
        raw_targets = (raw_targets,)
    targets = tuple(str(item).strip() for item in raw_targets if str(item).strip())
    actor = str(row.get("agent_id") or "").strip() or None
    location = str(row.get("location_id") or "").strip() or None
    payload = json.dumps(
        {
            "actor_id": actor,
            "location_id": location,
            "summary": summary,
            "target_ids": list(targets),
        },
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return deterministic_uuid(session_id, str(tick_id), str(ordinal), payload)


class _RowAdapter(NullAdapter):
    def __init__(self, rows: Sequence[Mapping[str, Any]] = ()) -> None:
        super().__init__()
        self._rows = list(rows)
        self.drain_calls = 0

    async def drain_external_events(self, tick: int) -> Sequence[Mapping[str, Any]]:
        self.drain_calls += 1
        return list(self._rows)


class _ForbiddenAdapter(NullAdapter):
    """Any adapter method call is a test failure (D55 rewind must be adapter-free)."""

    def __init__(self) -> None:
        super().__init__()
        self.calls: list[str] = []

    async def drain_external_events(self, tick: int) -> Sequence[Mapping[str, Any]]:
        self.calls.append("drain_external_events")
        raise AssertionError("drain_external_events must not be called on replay")

    async def apply_actions(self, tick: int, commands: Sequence[Any]) -> Sequence[str]:
        self.calls.append("apply_actions")
        raise AssertionError("apply_actions must not be called on replay")

    async def get_world_snapshot(self) -> Any:
        self.calls.append("get_world_snapshot")
        raise AssertionError("get_world_snapshot must not be called on replay")

    async def on_tick_end(self, tick: int, *, committed: Sequence[Any]) -> None:
        self.calls.append("on_tick_end")
        raise AssertionError("on_tick_end must not be called on replay")


class _ObservingRunner:
    """Minimal runner whose report depends on the observations (like the D54 replay tests)."""

    def __init__(self) -> None:
        self.observed: list[tuple[Any, ...]] = []

    async def run(
        self,
        agent_id: str,
        tick_id: int,
        *,
        observations: Sequence[Any] = (),
    ) -> Any:
        self.observed.append(tuple(observations))
        report = AgentTurnReport(
            agent_id=agent_id,
            attempts=1,
            degraded=False,
            action_type="WAIT",
            errors=tuple(str(event.event_id) for event in observations),
        )
        return SimpleNamespace(report=report, command=None, decision=None)

    async def run_recorded(
        self,
        agent_id: str,
        tick_id: int,
        *,
        decision: Any,
        observations: Sequence[Any] = (),
    ) -> Any:
        del decision
        return await self.run(agent_id, tick_id, observations=observations)


def _decision(agent_id: str = "kael") -> AgentDecision:
    return AgentDecision(
        decision_id=UUID("00000000-0000-4000-8000-000000000010"),
        session_id=SESSION,
        tick_id=0,
        agent_id=agent_id,
        context_id=UUID("00000000-0000-4000-8000-000000000011"),
        action=WaitAction(type="WAIT", duration_ticks=1, rationale="r"),
        rationale="r",
    )


def _engine(
    tmp_path: Path,
    *,
    adapter: AbstractEnvironmentAdapter | None = None,
    agents: Sequence[str] = (),
    turn_runner: object | None = None,
    interactive: bool = False,
    interactive_system2_every: int | None = None,
    synthesizer: object | None = None,
    session_id: str = SESSION,
    name: str = "trace.jsonl",
) -> TickEngine:
    return TickEngine(
        adapter=adapter or NullAdapter(),
        event_queue=EventQueue(),
        trace=TraceWriter(tmp_path / name),
        session_seed=42,
        agents=list(agents),
        session_id=session_id,
        turn_runner=turn_runner,
        synthesizer=synthesizer,
        enable_planner=False,
        interactive=interactive,
        interactive_system2_every=interactive_system2_every,
    )


# -- D55-T1: interactive profile --------------------------------------------------------------


def test_interactive_profile_constants_and_settings_defaults(tmp_path: Path) -> None:
    assert MAX_ATTEMPTS == 3
    assert INTERACTIVE_MAX_ATTEMPTS == 2
    settings = Settings(_env_file=None)
    assert settings.interactive is False
    assert settings.interactive_system2_every is None
    # An empty env value means "off", not invalid input.
    assert Settings(_env_file=None, interactive_system2_every="").interactive_system2_every is None

    for index, bad_every in enumerate((0, -2, True)):
        trace = TraceWriter(tmp_path / f"invalid-{index}.jsonl")
        try:
            with pytest.raises(ValueError):
                TickEngine(
                    adapter=NullAdapter(),
                    event_queue=EventQueue(),
                    trace=trace,
                    session_seed=42,
                    agents=[],
                    interactive_system2_every=bad_every,  # type: ignore[arg-type]
                )
        finally:
            trace.close()


# -- D55-T1: repair cap 1 measured on a synthetic failing-then-succeeding turn -----------------


class _RepairRepo:
    async def open_tasks(self, *_a: Any, **_k: Any) -> list[Any]:
        return []

    async def recent_events(self, *_a: Any, **_k: Any) -> list[Any]:
        return []


class _RepairRetriever:
    def __init__(self, ctx: GraphContext) -> None:
        self.repository = _RepairRepo()
        self._ctx = ctx

    async def retrieve(self, *_a: Any, **_k: Any) -> GraphContext:
        return self._ctx


class _RepairExec:
    def to_command(self, decision: Any, *, commit_tx_id: str, graph_version: int) -> Any:
        return SimpleNamespace(decision_id=decision.decision_id, turn_id=commit_tx_id)


class _RepairGate:
    def __init__(self) -> None:
        self.calls = 0

    async def commit_turn(self, ctx: Any, decision: Any, **_kw: Any) -> Any:
        self.calls += 1
        return SimpleNamespace(
            outcome=SimpleNamespace(replayed=False, turn_id="turn-1", graph_version_after=2)
        )


class _ScriptedModel:
    def __init__(self, script: list[Any]) -> None:
        self._script = list(script)
        self.calls = 0
        self.messages: list[list[Mapping[str, str]]] = []

    async def probe(self) -> InferenceCapabilities:
        return InferenceCapabilities(provider="mock", supports_json_schema=True)

    async def generate(self, messages: Any, *, max_tokens: int | None = None, **_kw: Any) -> Any:
        self.calls += 1
        self.messages.append(list(messages))
        item = self._script.pop(0)
        if isinstance(item, BaseException):
            raise item
        return InferenceOutcome(content=json.dumps(item), attempts=1, finish_reason="stop")


def _repair_ctx() -> GraphContext:
    return GraphContext(
        root_key="kael",
        tick=1,
        depth=2,
        graph_version=1,
        nodes=(
            GraphNode(key="kael", label="Agent", props={"name": "Kael", "visibility": "PUBLIC"}),
        ),
        edges=(),
    )


def _repair_runner(inference: Any, *, max_attempts: int) -> TurnRunner:
    return TurnRunner(
        retriever=_RepairRetriever(_repair_ctx()),  # type: ignore[arg-type]
        inference=inference,
        gatekeeper=_RepairGate(),  # type: ignore[arg-type]
        executor=_RepairExec(),  # type: ignore[arg-type]
        session_id="s",
        max_attempts=max_attempts,
    )


_INVALID = {"action": {"type": "WAIT", "duration_ticks": 1}}
_VALID = {
    "action": {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"},
    "rationale": "obserwuje",
}


async def test_interactive_repair_cap_1_succeeds_on_second_attempt() -> None:
    model = _ScriptedModel([_INVALID, _VALID])
    runner = _repair_runner(model, max_attempts=INTERACTIVE_MAX_ATTEMPTS)

    result = await runner.run("kael", 1)

    assert result.decision is not None
    assert result.report.attempts == 2
    assert result.report.degraded is False
    assert model.calls == 2
    # The interactive repair text names the 2-attempt cap.
    assert "REPAIR ATTEMPT 2/2" in str(model.messages[1][-1]["content"])


async def test_interactive_repair_cap_1_gives_up_where_default_would_repair() -> None:
    default_model = _ScriptedModel([_INVALID, _INVALID, _VALID])
    default = await _repair_runner(default_model, max_attempts=MAX_ATTEMPTS).run("kael", 1)
    assert default.decision is not None
    assert default.report.attempts == 3
    assert default_model.calls == 3
    assert "REPAIR ATTEMPT 2/3" in str(default_model.messages[1][-1]["content"])

    interactive_model = _ScriptedModel([_INVALID, _INVALID, _VALID])
    interactive = await _repair_runner(
        interactive_model, max_attempts=INTERACTIVE_MAX_ATTEMPTS
    ).run("kael", 1)
    assert interactive.decision is None
    assert interactive.report.degraded is True
    assert interactive.report.attempts == 2
    # Only 1 initial + 1 repair: the third scripted response is never requested.
    assert interactive_model.calls == 2
    assert len(interactive.report.rejected_attempts) == 2


# -- D55-T2/D1: S2 off the interactive tick barrier by default + throttle option ----------------


class _FakeSynthesizer:
    def __init__(self) -> None:
        self.commit_calls: list[int] = []
        self.spawn_calls: list[tuple[int, str]] = []
        self.calls = 0
        self.skipped = 0
        self.barrier_skipped = 0
        self.committed: list[Any] = []
        self.rejected: list[str] = []
        self.errors: list[str] = []
        self.replayed = 0
        self.rejection_reasons: dict[str, int] = {}
        self.last_error: str | None = None
        self.last_rejection: Any | None = None
        self.last_committed: str | None = None
        self._last_spawn_tick: int | None = None

    async def commit_staged(self) -> None:
        self.commit_calls.append(-1 if self._last_spawn_tick is None else self._last_spawn_tick)

    def maybe_spawn(
        self,
        tick: int,
        *,
        agents: Sequence[str] = (),
        located: Sequence[str] | None = None,
        agent_key: str | None = None,
    ) -> None:
        pool = sorted(located) if located else sorted(agents)
        key = pool[0] if pool else (agent_key or "")
        self.spawn_calls.append((tick, key))
        self._last_spawn_tick = tick


async def test_interactive_default_skips_s2_barrier_and_throttle_runs_every_n(
    tmp_path: Path,
) -> None:
    # Non-interactive: S2 barrier + spawn run on every tick (unchanged default).
    non_interactive_synth = _FakeSynthesizer()
    non_interactive = _engine(
        tmp_path, agents=["kael"], synthesizer=non_interactive_synth, name="non-interactive.jsonl"
    )
    try:
        await non_interactive.run_tick(0)
    finally:
        non_interactive.trace.close()
    assert len(non_interactive_synth.commit_calls) == 1
    assert non_interactive_synth.spawn_calls == [(0, "kael")]

    # Interactive default: S2 is off the interactive tick barrier (no commit, no spawn).
    default_synth = _FakeSynthesizer()
    default_engine = _engine(
        tmp_path,
        agents=["kael"],
        synthesizer=default_synth,
        interactive=True,
        name="interactive-default.jsonl",
    )
    try:
        for tick in range(3):
            await default_engine.run_tick(tick)
    finally:
        default_engine.trace.close()
    assert default_synth.commit_calls == []
    assert default_synth.spawn_calls == []

    # Interactive with an explicit throttle: S2 runs only on tick % N == 0.
    throttled_synth = _FakeSynthesizer()
    throttled = _engine(
        tmp_path,
        agents=["kael"],
        synthesizer=throttled_synth,
        interactive=True,
        interactive_system2_every=2,
        name="interactive-throttle.jsonl",
    )
    try:
        for tick in range(4):
            await throttled.run_tick(tick)
    finally:
        throttled.trace.close()
    assert [tick for tick, _ in throttled_synth.spawn_calls] == [0, 2]
    assert len(throttled_synth.commit_calls) == 2


# -- D55-T1: host external ingress through the D54 recorded path -------------------------------


async def test_host_external_event_is_recorded_through_d54_ingress_and_replayed(
    tmp_path: Path,
) -> None:
    adapter_row = {"agent_id": "marta", "summary": "Adapter sygnał", "target_ids": ["kael"]}
    host_row = {
        "agent_id": "kael",
        "summary": "Host sygnał",
        "target_ids": ["marta"],
        "location_id": "rynek",
    }
    live_runner = _ObservingRunner()
    live = _engine(
        tmp_path, adapter=_RowAdapter([adapter_row]), agents=["kael"], turn_runner=live_runner
    )
    try:
        live_report = await live.run_tick(3, host_external=[host_row])
    finally:
        live.trace.close()

    assert live.adapter.drain_calls == 1  # type: ignore[union-attr]
    assert [record.ordinal for record in live_report.external_events] == [0, 1]
    assert live_report.external_events[0].payload == {"summary": "Adapter sygnał"}
    host_record = live_report.external_events[1]
    expected_time = EXTERNAL_EVENT_EPOCH + timedelta(seconds=3)
    assert host_record.occurred_at == expected_time
    assert host_record.occurred_at.tzinfo == UTC
    assert host_record.actor_id == "kael"
    assert host_record.target_ids == ("marta",)
    assert host_record.location_id == "rynek"
    assert host_record.payload == {"summary": "Host sygnał"}
    assert str(host_record.event_id) == _canonical(SESSION, 3, 1, host_row)
    assert host_record.event_id.version == 4
    # The host event reached the agent's observations at the same tick it was recorded.
    assert live_runner.observed
    assert {str(event.event_id) for event in live_runner.observed[0]} == {
        str(record.event_id) for record in live_report.external_events
    }
    assert any(event.payload.get("summary") == "Host sygnał" for event in live_runner.observed[0])

    # Replay with recorded ingress: no adapter drain, same digest and observed payloads.
    replay_runner = _ObservingRunner()
    replay_adapter = _ForbiddenAdapter()
    replay = _engine(
        tmp_path,
        adapter=replay_adapter,
        agents=["kael"],
        turn_runner=replay_runner,
        name="replay-host.jsonl",
    )
    try:
        replay_report = await replay.run_tick(
            3,
            recorded_decisions={"kael": _decision()},
            recorded_external=live_report.external_events,
            replay=True,
        )
    finally:
        replay.trace.close()

    assert replay_adapter.calls == []
    assert replay_report.external_events == live_report.external_events
    assert [event.payload for event in replay_runner.observed[0]] == [
        event.payload for event in live_runner.observed[0]
    ]


async def test_host_external_event_and_recorded_external_are_mutually_exclusive(
    tmp_path: Path,
) -> None:
    engine = _engine(tmp_path, agents=[])
    try:
        with pytest.raises(ValueError):
            await engine.run_tick(0, recorded_external=(), host_external=[{"summary": "x"}])
        with pytest.raises(ValueError):
            await engine.run_tick(0, replay=True, host_external=[{"summary": "x"}])
    finally:
        engine.trace.close()


# -- D55-T3: replay mode skips every adapter call ----------------------------------------------


class _CommandRunner:
    def __init__(self, decision: AgentDecision) -> None:
        self.executor = ActionExecutor()
        self.decision = decision

    async def run(self, agent_id: str, tick_id: int, **_kw: Any) -> Any:
        raise AssertionError("normal inference path must not run")

    async def run_recorded(self, agent_id: str, tick_id: int, *, decision: Any, **_kw: Any) -> Any:
        del agent_id, tick_id
        command = self.executor.to_command(decision, commit_tx_id="turn-live", graph_version=1)
        report = AgentTurnReport(
            agent_id="kael",
            decision_id=decision.decision_id,
            attempts=1,
            degraded=False,
            action_type=decision.action.type,
        )
        return SimpleNamespace(report=report, command=command, decision=decision)


async def test_replay_mode_never_calls_the_adapter_and_matches_live_digest(
    tmp_path: Path,
) -> None:
    decision = _decision()
    live_adapter = _RowAdapter([])
    await live_adapter.initialize_world({}, seed=42)
    live_runner = _CommandRunner(decision)
    live = _engine(
        tmp_path,
        adapter=live_adapter,
        agents=["kael"],
        turn_runner=live_runner,
        session_id=SESSION,
        name="live-adapter.jsonl",
    )
    try:
        live_report = await live.run_tick(0, recorded_decisions={"kael": decision})
    finally:
        live.trace.close()
    assert live_adapter.drain_calls == 1

    replay_runner = _CommandRunner(decision)
    replay_adapter = _ForbiddenAdapter()
    replay = _engine(
        tmp_path,
        adapter=replay_adapter,
        agents=["kael"],
        turn_runner=replay_runner,
        session_id=SESSION,
        name="replay-adapter.jsonl",
    )
    try:
        replay_report = await replay.run_tick(
            0,
            recorded_decisions={"kael": decision},
            recorded_external=(),
            replay=True,
        )
    finally:
        replay.trace.close()

    assert replay_adapter.calls == []
    assert [command.model_dump(exclude={"issued_at"}) for command in replay_report.commands] == [
        command.model_dump(exclude={"issued_at"}) for command in live_report.commands
    ]
    assert replay_report.commands
    assert replay_report.deterministic_digest() == live_report.deterministic_digest()


# -- D55-T1: API host-paced surface without Neo4j (in-memory engine facade) --------------------


def _facade(tmp_path: Path, *, fixture: WorldFixture | None = None) -> SociusEngine:
    fixture = fixture or _fixture()
    adapter = NullAdapter()
    trace = TraceWriter(tmp_path / "facade-trace.jsonl")
    tick_engine = TickEngine(
        adapter=adapter,
        event_queue=EventQueue(),
        trace=trace,
        session_seed=42,
        agents=[],
        session_id=SESSION,
        enable_planner=False,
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
        session_id=SESSION,
        next_tick=0,
        tick_engine=tick_engine,
        recording_adapter=_RecordingAdapter(adapter),
        trace=trace,
        seed=42,
    )


async def test_api_step_and_submit_external_event_record_ingress_without_replay(
    tmp_path: Path,
) -> None:
    engine = _facade(tmp_path)
    try:
        with pytest.raises(ValueError):
            engine.submit_external_event()
        with pytest.raises(ValueError):
            engine.submit_external_event({"summary": "x", "unknown": 1})
        with pytest.raises(ValueError):
            engine.submit_external_event("not-a-mapping")  # type: ignore[arg-type]

        engine.submit_external_event(
            summary="Host sygnał",
            actor_id="kael",
            target_ids=("marta",),
            location_id="rynek",
        )
        report = await engine.step()
        assert report.tick_id == 0
        assert engine.next_tick == 1
        assert len(report.external_events) == 1
        record = report.external_events[0]
        assert record.payload == {"summary": "Host sygnał"}
        assert record.actor_id == "kael"
        assert record.target_ids == ("marta",)
        assert record.location_id == "rynek"
        expected = _canonical(
            SESSION,
            0,
            0,
            {
                "agent_id": "kael",
                "summary": "Host sygnał",
                "target_ids": ["marta"],
                "location_id": "rynek",
            },
        )
        assert str(record.event_id) == expected

        # Mapping form is accepted too (actor_id or agent_id).
        engine.submit_external_event({"summary": "Drugi", "agent_id": "barris"})
        second = await engine.step()
        assert second.tick_id == 1
        assert second.external_events[0].actor_id == "barris"

        # Pending host events cannot be combined with a recorded_external replay call.
        engine.submit_external_event(summary="Czeka")
        with pytest.raises(SessionError):
            await engine.run_tick(recorded_external=())
    finally:
        await engine.close()


# -- D55-T3: session bundle format + manifest validation (no DB needed before validation) ------


async def test_session_bundle_roundtrip_and_manifest_fields(tmp_path: Path) -> None:
    now = datetime(2026, 1, 1, tzinfo=UTC)
    report = TickReport(
        session_id=SESSION,
        tick_id=0,
        status="COMMIT",
        rng_seed=42,
        graph_version_before=0,
        graph_version_after=1,
        agents=(AgentTurnReport(agent_id="kael", action_type="WAIT", attempts=1),),
        trace_id=f"{SESSION}:tick:0",
        started_at=now,
        finished_at=now,
    )
    report = report.model_copy(update={"recorded_digest": report.deterministic_digest()})
    fixture = _fixture()
    manifest = SessionManifest(
        bundle_version=SESSION_BUNDLE_VERSION,
        fixture_sha256=fixture_sha256(fixture),
        seed=42,
        session_id=SESSION,
        profile={"interactive": False},
        prompt_manifest_sha256=await prompt_manifest_sha256(),
        last_tick=0,
        tick_digests=(
            SessionTickDigest(tick_id=0, deterministic_digest=report.deterministic_digest()),
        ),
    )
    external_record = ExternalEventRecord(
        ordinal=0,
        event_id=UUID("00000000-0000-4000-8000-000000000020"),
        tick_id=0,
        occurred_at=now,
        actor_id="kael",
        payload={"summary": "sygnał"},
    )
    bundle_dir = tmp_path / "bundle"
    write_session_bundle(
        bundle_dir,
        manifest=manifest,
        reports=[report],
        decisions={0: {"kael": _decision()}},
        degraded_reports={0: {}},
        external={0: (external_record,)},
    )

    for name in (MANIFEST_FILE, TRACE_FILE, DECISIONS_FILE, EXTERNAL_EVENTS_FILE):
        assert (bundle_dir / name).is_file(), name
    loaded = read_session_bundle(bundle_dir)
    assert loaded.manifest == manifest
    assert loaded.reports == (report,)
    assert loaded.decisions[0]["kael"] == _decision()
    assert loaded.degraded_reports[0] == {}
    assert loaded.external[0] == (external_record,)

    # Malformed JSON is a typed integrity error; a missing directory is a SessionError.
    (bundle_dir / TRACE_FILE).write_text("{not-json\n", encoding="utf-8")
    with pytest.raises(SessionIntegrityError):
        read_session_bundle(bundle_dir)
    with pytest.raises(SessionError):
        read_session_bundle(tmp_path / "missing")


async def test_fixture_and_prompt_manifest_fingerprints_are_stable_and_sensitive(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _fixture()
    assert fixture_sha256(fixture) == fixture_sha256(fixture)
    raw = json.loads(WORLD.read_text(encoding="utf-8"))
    raw["agents"][0]["name"] = "Kael-2"
    assert fixture_sha256(WorldFixture.model_validate(raw)) != fixture_sha256(fixture)

    first = await prompt_manifest_sha256()
    second = await prompt_manifest_sha256()
    assert first == second
    assert len(first) == 64

    import socius_engine.orchestrator.turn as turn_module

    monkeypatch.setattr(turn_module, "SYSTEM_PROMPT", turn_module.SYSTEM_PROMPT + " ZMIANA")
    assert await prompt_manifest_sha256() != first


async def test_save_session_and_rewind_refuse_tampered_bundle_before_world_reset(
    tmp_path: Path,
) -> None:
    engine = _facade(tmp_path)
    try:
        await engine.step()
        bundle_dir = tmp_path / "bundle"
        await engine.save_session(bundle_dir)
        manifest_data = json.loads((bundle_dir / MANIFEST_FILE).read_text(encoding="utf-8"))
        assert manifest_data["last_tick"] == 0
        assert manifest_data["bundle_version"] == 1
        assert manifest_data["profile"]["interactive"] is False
        assert len(manifest_data["tick_digests"]) == 1

        # Tampered manifest digest -> refused before any DB/world reset (settings URI is unusable).
        tampered = tmp_path / "tampered-manifest"
        tampered.mkdir()
        for name in (TRACE_FILE, DECISIONS_FILE, EXTERNAL_EVENTS_FILE):
            (tampered / name).write_bytes((bundle_dir / name).read_bytes())
        bad_manifest = dict(manifest_data)
        bad_manifest["tick_digests"] = [
            {
                "tick_id": 0,
                "deterministic_digest": "0" * 64,
            }
        ]
        (tampered / MANIFEST_FILE).write_text(json.dumps(bad_manifest), encoding="utf-8")
        with pytest.raises(SessionIntegrityError):
            await engine.rewind(0, session_dir=tampered)

        # Tampered trace digest -> also refused.
        tampered_trace = tmp_path / "tampered-trace"
        tampered_trace.mkdir()
        (tampered_trace / MANIFEST_FILE).write_bytes((bundle_dir / MANIFEST_FILE).read_bytes())
        (tampered_trace / DECISIONS_FILE).write_bytes((bundle_dir / DECISIONS_FILE).read_bytes())
        (tampered_trace / EXTERNAL_EVENTS_FILE).write_bytes(
            (bundle_dir / EXTERNAL_EVENTS_FILE).read_bytes()
        )
        record = json.loads((bundle_dir / TRACE_FILE).read_text(encoding="utf-8").strip())
        record["recorded_digest"] = "f" * 64
        (tampered_trace / TRACE_FILE).write_text(json.dumps(record) + "\n", encoding="utf-8")
        with pytest.raises(SessionIntegrityError):
            await engine.rewind(0, session_dir=tampered_trace)

        # Incompatible seed/profile/prompt -> SessionError (also before any reset).
        for field, value in (
            ("seed", 43),
            ("profile", {"interactive": True}),
            ("prompt_manifest_sha256", "a" * 64),
            ("fixture_sha256", "b" * 64),
        ):
            incompatible = tmp_path / f"incompatible-{field}"
            incompatible.mkdir()
            for name in (TRACE_FILE, DECISIONS_FILE, EXTERNAL_EVENTS_FILE):
                (incompatible / name).write_bytes((bundle_dir / name).read_bytes())
            data = dict(manifest_data)
            data[field] = value
            (incompatible / MANIFEST_FILE).write_text(json.dumps(data), encoding="utf-8")
            with pytest.raises(SessionError):
                await engine.rewind(0, session_dir=incompatible)

        # Rewinding beyond the saved last tick is refused; no saved session is refused.
        with pytest.raises(SessionError):
            await engine.rewind(1, session_dir=bundle_dir)
        fresh = _facade(tmp_path / "fresh")
        try:
            with pytest.raises(SessionError):
                await fresh.rewind(0)
        finally:
            await fresh.close()
    finally:
        await engine.close()
